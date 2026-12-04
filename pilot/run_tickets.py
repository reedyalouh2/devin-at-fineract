"""Send Fineract tickets to Devin, one session per ticket, and record what happened.

    python3 pilot/run_tickets.py --arm deployed --tickets tickets.example.csv          # dry run
    python3 pilot/run_tickets.py --arm baseline --tickets tickets.csv --run-id pilot-1 --live

Without --live nothing leaves your machine: a fake Devin API plays each session forward, so you can
check prompts, payloads and the run log before spending ACUs.

Each run directory holds sessions.jsonl, an append-only log. A "started" line is written as soon as a
session exists and a "finished" line when it stops, so an interrupted run resumes by polling the
sessions it already started instead of starting them again.
"""

import argparse
import csv
import datetime as dt
import hashlib
import json
import pathlib
import re
import string
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import config as cfg  # noqa: E402
from devin_client import DevinClient  # noqa: E402
from fake_devin import FakeDevin  # noqa: E402
from schema_check import validate  # noqa: E402


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_tickets(path):
    with open(path, newline="") as f:
        rows = [row for row in csv.DictReader(f) if row.get("ticket_key", "").strip()]
    for row in rows:
        row["ticket_key"] = row["ticket_key"].strip()
    return rows


def build_prompt(template_text, ticket, config):
    fineract = config["fineract"]
    return string.Template(template_text).substitute(
        ticket_key=ticket["ticket_key"],
        ticket_summary=ticket.get("summary", "").strip(),
        ticket_description=ticket.get("description", "").strip() or "(no description in JIRA)",
        jira_url=ticket.get("jira_url") or f"https://issues.apache.org/jira/browse/{ticket['ticket_key']}",
        open_prs=ticket.get("open_prs", "").strip() or "none found",
        fork_repo=fineract["fork_repo"],
        allow_test_stack="yes" if fineract.get("allow_test_stack") else "no",
        repro_branch=(ticket.get("repro_branch") or "").strip() or "none; reproduce it yourself first",
        assisted_by=(fineract.get("assisted_by") or "Devin").strip(),
    )


def knowledge_ids_for(arm, ids):
    """'none' gives [] (no Knowledge at all); 'deployment' gives the ids sync_primitives.py saved;
    'all' gives None, which the API reads as every Knowledge entry in the organization."""
    choice = arm.get("knowledge", "none")
    if choice == "none":
        return []
    if choice == "all":
        return None
    if choice == "deployment":
        knowledge = sorted(ids.get("knowledge", {}).values())
        if not knowledge:
            raise SystemExit("No Knowledge ids in devin/ids.json. Run pilot/sync_primitives.py --apply first.")
        return knowledge
    raise SystemExit(f"Unknown knowledge setting {choice!r}")


def instructions_fingerprint(arm):
    """One hash over everything a mode tells Devin that lives in this repository: the prompt, the skill it names,
    and the Knowledge files when the mode uses them. A run must use one version throughout."""
    template = (cfg.ROOT / arm["prompt"]).read_text()
    parts = [template]
    for name in re.findall(r"@skills:([\w-]+)", template):
        skill = cfg.ROOT / ".agents" / "skills" / name / "SKILL.md"
        parts.append(skill.read_text() if skill.exists() else f"(missing skill {name})")
    if arm.get("knowledge") == "deployment":
        parts += [f.read_text() for f in sorted((cfg.ROOT / "devin" / "knowledge").glob("*.md"))]
    return hashlib.sha256("\n\x1e\n".join(parts).encode()).hexdigest()[:16]


def read_log(run_dir):
    """Latest line per (arm, ticket)."""
    latest = {}
    log = run_dir / "sessions.jsonl"
    if log.exists():
        for line in log.read_text().splitlines():
            if line.strip():
                record = json.loads(line)
                latest[(record["arm"], record["ticket"])] = record
    return latest


class Runner:
    def __init__(self, client, config, arm_name, run_dir, dry_run, sleep=time.sleep, log=print):
        self.client, self.config, self.arm_name, self.run_dir = client, config, arm_name, pathlib.Path(run_dir)
        self.arm = config["arms"][arm_name]
        self.devin = config["devin"]
        self.dry_run, self.sleep, self.log = dry_run, sleep, log
        self.template = (cfg.ROOT / self.arm["prompt"]).read_text()
        schema_path = self.arm.get("schema")
        self.schema = json.loads((cfg.ROOT / schema_path).read_text()) if schema_path else None
        self.cap = int(self.arm.get("max_acu_limit") or self.devin["max_acu_per_session"])
        self.fingerprint = instructions_fingerprint(self.arm)
        self.run_dir.mkdir(parents=True, exist_ok=True)

    def append(self, record):
        with (self.run_dir / "sessions.jsonl").open("a") as f:
            f.write(json.dumps(record, sort_keys=True) + "\n")

    def committed_acus(self, records):
        """ACUs this mode has spent in this run, plus the caps of its sessions that may still be spending.

        A session the runner stopped watching (timed out) keeps running on Devin until its cap, so it counts at
        its cap, not at what it had spent when the runner looked away."""
        total = 0.0
        for r in records.values():
            if r["event"] == "finished" and not r.get("timed_out"):
                total += r["acus_consumed"] if r.get("acus_consumed") is not None else r["acu_cap"]
            else:
                total += max(r.get("acus_consumed") or 0.0, r["acu_cap"])
        return total

    def start(self, ticket, ids):
        cap = self.cap
        request = {
            "title": f"{ticket['ticket_key']} [{self.arm_name}]",
            "tags": list(self.arm.get("tags", [])) + [ticket["ticket_key"]],
            "knowledge_ids": knowledge_ids_for(self.arm, ids),
            "max_acu_limit": cap,
            "structured_output_schema": self.schema,
            "playbook_id": self.arm.get("playbook_id") or None,
        }
        prompt = build_prompt(self.template, ticket, self.config)
        created = self.client.create_session(prompt, **request)
        record = {
            "event": "started", "run_id": self.run_dir.name, "arm": self.arm_name, "ticket": ticket["ticket_key"],
            "session_id": created["session_id"], "url": created["url"], "started_at": now(), "acu_cap": cap,
            "dry_run": self.dry_run, "api": self.devin["api"], "title": request["title"], "tags": request["tags"],
            "knowledge_ids": request["knowledge_ids"], "structured_output_requested": self.schema is not None,
            "repro_branch": (ticket.get("repro_branch") or "").strip() or None,
            "template_sha256": hashlib.sha256(self.template.encode()).hexdigest()[:16],
            "instructions_sha256": self.fingerprint,
            "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest()[:16],
        }
        self.append(record)
        self.log(f"started  {record['ticket']} -> {record['session_id']} {record['url']}")
        return record

    def finish(self, record, session, timed_out=False):
        output = session["structured_output"]
        errors = validate(output, self.schema) if (self.schema and output is not None) else []
        if self.schema and output is None:
            errors = ["no structured output"]
        finished = dict(record, event="finished", finished_at=now(), status=session["status"],
                        timed_out=timed_out, acus_consumed=session["acus_consumed"],
                        pull_requests=session["pull_requests"], structured_output=output,
                        structured_output_errors=errors, raw=session["raw"])
        self.append(finished)
        outcome = (output.get("outcome") or output.get("verdict") or "-") if isinstance(output, dict) else "-"
        self.log(f"finished {record['ticket']}: status={session['status']} outcome={outcome} "
                 f"acus={session['acus_consumed']} prs={len(session['pull_requests'])}"
                 + (f" schema_errors={len(errors)}" if errors else "")
                 + (" (timed out: the session keeps running on Devin until its ACU cap)" if timed_out else ""))
        return finished

    def run(self, tickets, ids):
        records = {k: v for k, v in read_log(self.run_dir).items() if k[0] == self.arm_name}
        earlier = {r["instructions_sha256"] for r in records.values() if r.get("instructions_sha256")}
        if earlier - {self.fingerprint}:
            raise SystemExit(f"The {self.arm_name} prompt, skill or Knowledge changed since this run's first "
                             f"{self.arm_name} session. One run must use one version throughout: restore the "
                             "files, or start a new run id.")
        running = {r["session_id"]: r for r in records.values() if r["event"] == "started"}
        pending = [t for t in tickets if (self.arm_name, t["ticket_key"]) not in records]
        if running:
            self.log(f"resuming {len(running)} session(s) already started in {self.run_dir}")
        all_records = dict(records)  # the budget is per mode, so one mode can't spend another's share
        budget = float(self.devin["run_budget_acu"])
        deadline_s = float(self.devin.get("session_timeout_minutes", 240)) * 60
        stopped_for_budget = False

        while pending or running:
            while pending and len(running) < int(self.devin["max_concurrent"]):
                if self.committed_acus(all_records) + self.cap > budget:
                    stopped_for_budget = True
                    break
                record = self.start(pending.pop(0), ids)
                running[record["session_id"]] = record
                all_records[(record["arm"], record["ticket"])] = record
            if not running:
                break
            self.sleep(float(self.devin["poll_seconds"]))
            for session_id, record in list(running.items()):
                session = self.client.get_session(session_id)
                started = dt.datetime.fromisoformat(record["started_at"])
                elapsed = (dt.datetime.now(dt.timezone.utc) - started).total_seconds()
                if session["stopped"] or elapsed > deadline_s:
                    finished = self.finish(record, session, timed_out=not session["stopped"])
                    all_records[(finished["arm"], finished["ticket"])] = finished
                    del running[session_id]
        self.record_not_started([t["ticket_key"] for t in pending])
        if stopped_for_budget and pending:
            self.log(f"stopped: the {self.arm_name} budget of {budget:g} ACUs leaves no room for {len(pending)} "
                     f"more session(s) at {self.cap} ACUs each. They're listed in not-started.json, and the "
                     "scorecard shows them.")
        return read_log(self.run_dir)

    def record_not_started(self, keys):
        """Tickets this mode didn't reach, so the scorecard can't quietly compare unequal lists."""
        path = self.run_dir / "not-started.json"
        data = json.loads(path.read_text()) if path.exists() else {}
        if keys:
            data[self.arm_name] = keys
        else:
            data.pop(self.arm_name, None)
        if data:
            path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
        elif path.exists():
            path.unlink()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--arm", required=True, help="baseline or deployed (a section under [arms] in the config)")
    p.add_argument("--tickets", required=True, help="CSV with ticket_key, summary, description, jira_url, open_prs")
    p.add_argument("--run-id", help="name of the run directory under runs/")
    p.add_argument("--config", help="config file (default: config.toml, else config.example.toml)")
    p.add_argument("--limit", type=int, help="only the first N tickets")
    p.add_argument("--live", action="store_true", help="call the real Devin API (spends ACUs)")
    args = p.parse_args(argv)

    config = cfg.load(args.config)
    if args.arm not in config["arms"]:
        raise SystemExit(f"No [arms.{args.arm}] in {config['_path']}")
    tickets = load_tickets(args.tickets)[: args.limit]
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    run_id = args.run_id or (f"dry-run-{stamp}" if not args.live else f"run-{stamp}")
    if not args.live and not run_id.startswith("dry-run"):
        run_id = f"dry-run-{run_id}"  # dry-run records never land where real evidence goes
    devin = config["devin"]

    if args.live:
        client = DevinClient(api=devin["api"], org_id=devin.get("org_id") or None)
        sleep = time.sleep
        ids = cfg.load_ids()
    else:
        fake = FakeDevin(fork_repo=config["fineract"]["fork_repo"], api=devin["api"])
        client = DevinClient(api_key="dry-run", api=devin["api"], org_id=devin.get("org_id") or "org-dryrun",
                             transport=fake, sleep=lambda s: None)
        sleep = lambda s: None  # noqa: E731
        ids = cfg.load_ids()
        if not ids.get("knowledge") and config["arms"][args.arm].get("knowledge") == "deployment":
            ids = {"knowledge": {"(dry run)": "note-dryrun-001"}}
        print(f"DRY RUN with {config['_path']}: nothing is sent to Devin. Add --live to spend ACUs.")

    runner = Runner(client, config, args.arm, cfg.ROOT / "runs" / run_id, dry_run=not args.live, sleep=sleep)
    if tickets:
        first = build_prompt(runner.template, tickets[0], config)
        print(f"--- prompt for {tickets[0]['ticket_key']} ({args.arm}) ---\n{first}\n---")
    records = runner.run(tickets, ids)
    finished = [r for r in records.values() if r["arm"] == args.arm and r["event"] == "finished"]
    print(f"{len(finished)} finished session(s) logged in {runner.run_dir / 'sessions.jsonl'}")


if __name__ == "__main__":
    main()
