"""Turn a backlog check (the reproduce mode) into the report a maintainer reads, plus the next fix list.

    python3 pilot/backlog_report.py runs/backlog-1 --tickets tickets.csv

Writes, in the run directory:
  backlog-report.md    what Devin found for each bug, with evidence, and draft JIRA comments for a person to
                       check and post (Devin never posts)
  fix-candidates.csv   reproduced bugs that look small enough to fix, in the tickets.csv format with the
                       branch holding the failing test, ready for: run_tickets.py --arm deployed
"""

import argparse
import csv
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import config as cfg  # noqa: E402
from run_tickets import read_log  # noqa: E402

JIRA = "https://issues.apache.org/jira/browse"
UPSTREAM = "https://github.com/apache/fineract"
VERDICTS = [  # (verdict, heading, what happens next)
    ("reproduced", "Still happens: a failing test proves it", "Fix it, starting from the test"),
    ("not_reproduced", "No longer happens: probably already fixed", "Ask the reporter to confirm, then close"),
    ("needs_live_instance", "Needs a running server to show", "A person checks it with the test stack"),
    ("needs_info", "Not enough information to test", "Ask the reporter the questions below"),
    ("not_a_bug", "Works as designed, with evidence", "A maintainer decides"),
]
FIXABLE = {"small", "medium"}
TICKET_COLUMNS = ["ticket_key", "summary", "description", "jira_url", "open_prs", "repro_branch"]


def results(run_dir):
    """(record, reproduction result or None) for every finished reproduce-mode session."""
    out = []
    for record in read_log(pathlib.Path(run_dir)).values():
        if record["event"] != "finished" or record["arm"] != cfg.BACKLOG_ARM:
            continue
        output = record.get("structured_output")
        valid = isinstance(output, dict) and output.get("verdict") and not record.get("structured_output_errors")
        out.append((record, output if valid else None))
    return sorted(out, key=lambda pair: int(pair[0]["ticket"].split("-")[1]))


def link_ticket(key):
    return f"[{key}]({JIRA}/{key})"


def link_branch(fork, branch):
    return f"[{branch}](https://github.com/{fork}/tree/{branch})" if branch else "none"


def link_commit(commit):
    if not commit or not commit.get("commit"):
        return "unknown"
    sha = commit["commit"]
    subject = f" {commit['subject']}" if commit.get("subject") else ""
    return f"[`{sha[:9]}`]({UPSTREAM}/commit/{sha}){subject}"


def jira_comment(output, fork):
    evidence = output.get("evidence") or {}
    branch_url = (f"https://github.com/{fork}/tree/{evidence['branch']}" if evidence.get("branch")
                  else "(the test branch wasn't pushed; ask Devin's operator)")
    verdict = output["verdict"]
    if verdict == "reproduced":
        text = (f"I reproduced this on the current develop branch. A test that shows it, "
                f"{evidence.get('test', '')}, fails with:\n\n{{noformat}}\n{evidence.get('output', '').strip()}\n"
                f"{{noformat}}\n\nThe test is on {branch_url}. I'll follow up with a fix unless someone else is on it.")
    elif verdict == "not_reproduced":
        fixed = output.get("likely_fixed_by") or {}
        text = (f"I couldn't reproduce this on the current develop branch: a test for the reported behaviour, "
                f"{evidence.get('test', '')}, passes ({branch_url}).")
        if fixed.get("commit"):
            reason = (fixed.get("reason") or "").strip().rstrip(".")
            text += f" It looks fixed by {UPSTREAM}/commit/{fixed['commit']}" + (f": {reason}." if reason else ".")
        text += " Could the reporter confirm, so the ticket can be closed?"
    elif verdict == "needs_info":
        questions = "\n".join(f"* {q}" for q in output.get("questions_for_reporter", []))
        text = f"I'd like to reproduce this. Could you share:\n{questions}"
    else:
        return None
    return text + "\n\n(Checked with help from Devin, an AI coding agent; I reviewed the evidence myself.)"


def to_markdown(run_id, pairs, fork):
    dry = any(record.get("dry_run") for record, _ in pairs)
    acus = [r["acus_consumed"] for r, _ in pairs if r.get("acus_consumed") is not None]
    by_verdict = {}
    for record, output in pairs:
        by_verdict.setdefault(output["verdict"] if output else "no_result", []).append((record, output))

    lines = [f"# Backlog check: {run_id}", ""]
    if dry:
        lines += ["> **DRY RUN.** No Devin session ran. This only shows the report's shape.", ""]
    cost = (f", spending **{sum(acus):.1f} ACUs** (about {sum(acus) / len(acus):.1f} per bug)"
            if acus and len(acus) == len(pairs) else "")
    lines += [f"Devin checked **{len(pairs)} open bugs** against Fineract's current code{cost}.", "",
              "| What Devin found | Bugs | What happens next |", "|---|---|---|"]
    for verdict, heading, next_step in VERDICTS:
        lines.append(f"| {heading} | {len(by_verdict.get(verdict, []))} | {next_step} |")
    lines.append(f"| No usable result (failed, timed out or invalid) | {len(by_verdict.get('no_result', []))} "
                 "| Rerun or drop |")

    for verdict, heading, _ in VERDICTS:
        group = by_verdict.get(verdict, [])
        if not group:
            continue
        lines += ["", f"## {heading}", ""]
        if verdict == "reproduced":
            lines += ["| Ticket | What's wrong | Failing test | Fix size |", "|---|---|---|---|"]
            for r, o in group:
                ev = o.get("evidence") or {}
                lines.append(f"| {link_ticket(r['ticket'])} | {o['summary']} | {link_branch(fork, ev.get('branch'))} "
                             f"| {o.get('fix_size', 'unknown')} |")
        elif verdict == "not_reproduced":
            lines += ["| Ticket | Finding | Test that now passes | Likely fixed by |", "|---|---|---|---|"]
            for r, o in group:
                ev = o.get("evidence") or {}
                lines.append(f"| {link_ticket(r['ticket'])} | {o['summary']} | {link_branch(fork, ev.get('branch'))} "
                             f"| {link_commit(o.get('likely_fixed_by'))} |")
        else:
            lines += ["| Ticket | Finding |", "|---|---|"]
            lines += [f"| {link_ticket(r['ticket'])} | {o['summary']} |" for r, o in group]

    comments = [(r, jira_comment(o, fork)) for r, o in pairs if o]
    comments = [(r, c) for r, c in comments if c]
    if comments:
        lines += ["", "## Comments to post on JIRA", "",
                  "Drafts for you to check against the evidence and post yourself. Devin never posts.", ""]
        for r, comment in comments:
            lines += [f"### {r['ticket']}", "", "```", comment, "```", ""]
    return "\n".join(lines).rstrip() + "\n"


def fix_candidates(pairs, tickets):
    rows = []
    for record, output in pairs:
        if output and output["verdict"] == "reproduced" and output.get("fix_size") in FIXABLE:
            ticket = dict(tickets.get(record["ticket"], {"ticket_key": record["ticket"]}))
            ticket["repro_branch"] = (output.get("evidence") or {}).get("branch", "")
            rows.append({k: ticket.get(k, "") for k in TICKET_COLUMNS})
    return rows


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("run_dir")
    p.add_argument("--tickets", help="the tickets CSV the backlog check ran on, to copy ticket text into the fix list")
    p.add_argument("--config")
    args = p.parse_args(argv)
    run_dir = pathlib.Path(args.run_dir)
    fork = cfg.load(args.config)["fineract"]["fork_repo"]

    pairs = results(run_dir)
    if not pairs:
        raise SystemExit(f"No finished reproduce-mode sessions in {run_dir / 'sessions.jsonl'}")
    report = to_markdown(run_dir.name, pairs, fork)
    (run_dir / "backlog-report.md").write_text(report)

    tickets = {}
    if args.tickets:
        with open(args.tickets, newline="") as f:
            tickets = {row["ticket_key"].strip(): row for row in csv.DictReader(f) if row.get("ticket_key")}
    rows = fix_candidates(pairs, tickets)
    with (run_dir / "fix-candidates.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=TICKET_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(report)
    print(f"{len(rows)} fix candidate(s) in {run_dir / 'fix-candidates.csv'}")


if __name__ == "__main__":
    main()
