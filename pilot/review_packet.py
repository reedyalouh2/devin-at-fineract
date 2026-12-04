"""Turn what Devin reports about each fix into a review packet for the person who will sign it.

    python3 pilot/review_packet.py runs/pilot-1

Devin's code is cheap; a Fineract reviewer's minutes are not. A packet puts each claim Devin makes next
to the evidence for it, raises a red flag wherever the evidence doesn't back the claim, and lists what
the submitter checks before signing, because Fineract's AI policy makes them accountable for every line.

Writes, in runs/<id>/packets/:
  README.md         the review queue: cleanest branches first
  <TICKET>.md       the review packet
  <TICKET>.pr.md    a pull request description in Fineract's own template, checklist left for you to tick;
                    drafted only for a fix with no red flags
"""

import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import config as cfg  # noqa: E402
from run_tickets import read_log  # noqa: E402

JIRA = "https://issues.apache.org/jira/browse"
QUEUE = [  # (outcome, heading); the order is the order a submitter works in
    ("ready_for_review", "Ready for your review"),
    ("needs_human", "Devin needs an answer from you"),
    ("already_addressed", "Already fixed or in progress elsewhere"),
    ("not_reproducible", "Couldn't reproduce"),
    ("blocked_environment", "Stopped by the machine"),
]
TEMPLATE = "https://github.com/apache/fineract/blob/develop/.github/pull_request_template.md"
# Copied from apache/fineract .github/pull_request_template.md (Apache License 2.0), develop on 2026-12-02.
# The boxes stay unticked: ticking them is the submitter's statement, not Devin's.
FINERACT_CHECKLIST = """## Checklist

Please make sure these boxes are checked before submitting your pull request - thanks!

- [ ] Write the commit message as per [our guidelines](https://github.com/apache/fineract/blob/develop/CONTRIBUTING.md#pull-requests)
- [ ] Acknowledge that we will not review PRs that are not passing the build _("green")_ - it is your responsibility to get a proposed PR to pass the build, not primarily the project's maintainers.
- [ ] Create/update [unit or integration tests](https://fineract.apache.org/docs/current/#_testing) for verifying the changes made.
- [ ] Follow our [coding conventions](https://cwiki.apache.org/confluence/display/FINERACT/Coding+Conventions).
- [ ] Add required Swagger annotation and update API documentation at fineract-provider/src/main/resources/static/legacy-docs/apiLive.htm with details of any API changes
- [ ] [This PR must not be a "code dump"](https://cwiki.apache.org/confluence/display/FINERACT/Pull+Request+Size+Limit). Large changes can be made in a branch, with assistance. Ask for help on the [developer mailing list](https://fineract.apache.org/#contribute).
- [ ] If merging this PR resolves a JIRA issue, I will mark that issue as resolved and set "Fix Version/s" appropriately.
- [ ] I followed the [AI Policy](https://github.com/apache/fineract/blob/develop/CONTRIBUTING.md#ai-policy).

Your assigned reviewer(s) will follow our [guidelines for code reviews](https://cwiki.apache.org/confluence/display/FINERACT/Code+Review+Guide).
"""


def is_test_file(path):
    return "/src/test/" in path or path.startswith(("integration-tests/", "fineract-e2e-tests"))


def red_flags(output, schema_errors=(), repro_branch=None):
    """Every place Devin's claims and its evidence disagree. An empty list means the packet is consistent,
    not that the change is right: that is still the submitter's call. repro_branch: where the backlog check
    left a failing test for this bug, if it ran."""
    flags = [f"Devin's report doesn't match the schema: {e}" for e in schema_errors]
    check = output.get("pre_review_check") or {}
    reproduced = (output.get("reproduced") or {}).get("status", "no")
    tests = output.get("tests") or {}
    ran = tests.get("ran") or []
    if output.get("outcome") != "ready_for_review":
        return flags
    if not check.get("ran"):
        flags.append("Devin didn't run the pre-review check.")
    elif check.get("blocked"):
        flags.append("The pre-review check blocked this branch: " + ", ".join(check.get("blocking_rules") or ["?"]))
    if reproduced != "failing_test_before_fix":
        flags.append("No test failed before the fix, so nothing shows the bug existed and is now gone."
                     + (f" The backlog check left a failing test on `{repro_branch}`, and this fix doesn't use it."
                        if repro_branch else ""))
        if output.get("confidence") == "high":
            flags.append("Devin says high confidence without a test that failed first.")
    if not tests.get("added"):
        flags.append("No test was added. Fineract asks for one with every change.")
    if not any(t.get("result") == "pass" for t in ran):
        flags.append("Devin reports no test it ran and saw pass.")
    flags += [f"A test Devin ran failed: `{t.get('command', '?')}`" for t in ran if t.get("result") == "fail"]
    title, commits = output.get("proposed_pr_title"), output.get("commits") or []
    if not title:
        flags.append("No pull request title proposed.")
    elif len(commits) == 1 and commits[0].get("subject") != title:
        flags.append("A one-commit pull request needs the commit's first line to equal the title.")
    if not output.get("files_changed"):
        flags.append("Devin listed no changed files.")
    return flags


def finished_fixes(run_dir):
    """(record, output, schema errors) for finished fix sessions that returned a structured result."""
    out = []
    for record in read_log(pathlib.Path(run_dir)).values():
        output = record.get("structured_output")
        if record["event"] == "finished" and record["arm"] != cfg.BACKLOG_ARM and isinstance(output, dict) \
                and output.get("outcome"):
            out.append((record, output, record.get("structured_output_errors") or []))
    return sorted(out, key=lambda item: int(item[0]["ticket"].split("-")[1]))


def verify_steps(output, fork, flags=()):
    branch = output.get("branch", "<branch>")
    production = [f for f in output.get("files_changed") or [] if not is_test_file(f)]
    commands = [t["command"] for t in (output.get("tests") or {}).get("ran") or [] if t.get("result") == "pass"]
    title = output.get("proposed_pr_title", "<title>")
    lines = ["Run these in your own Fineract checkout (`origin` is the fork, `upstream` is apache/fineract). "
             "`$KIT` is where you cloned this kit.", "",
             "- [ ] **Read every changed line.** You sign it, so you need to be able to explain it.",
             "  ```bash", f"  git fetch origin {branch}", "  git diff upstream/develop...FETCH_HEAD", "  ```"]
    if production and commands:
        lines += ["- [ ] **See the bug without the fix.** Take the fix out, keep the new test, and run it. "
                  "It should fail for the reason in the ticket.",
                  "  ```bash", "  git switch --detach FETCH_HEAD",
                  f"  git diff upstream/develop...FETCH_HEAD -- {' '.join(production)} | git apply -R",
                  f"  {commands[0]}", "  ```",
                  "- [ ] **See it fixed.** Put the fix back and run what Devin ran. Everything should pass.",
                  "  ```bash", "  git reset --hard FETCH_HEAD", *[f"  {c}" for c in commands], "  ```"]
    lines += ["- [ ] **Make the commits yours.** This re-authors and signs them, keeps the `Assisted-By` "
              "trailer, and checks the JIRA status, signatures and title. It pushes nothing.",
              "  ```bash", f"  \"$KIT\"/checks/prepare_submission.sh . {branch} \"{title}\"", "  ```",
              "- [ ] **Open the pull request yourself** with the description in "
              f"`{output.get('ticket')}.pr.md`, ticking each box only if it's true.",
              "- [ ] **Answer the reviewers yourself.** Devin doesn't comment on apache/fineract."]
    if flags:  # no draft while the evidence doesn't back the claims: a draft would make the branch look ready
        which = "the red flag" if len(flags) == 1 else f"all {len(flags)} red flags"
        lines.insert(2, f"- [ ] **Resolve {which} above**, yourself or by sending the branch back to Devin.")
        lines[-2] = ("- [ ] **Open the pull request yourself**, writing the description in Fineract's "
                     f"[template]({TEMPLATE}). None is drafted for a branch with red flags, so a draft "
                     "never makes a branch look ready.")
    return lines


def packet(record, output, errors, fork):
    ticket = output.get("ticket", record["ticket"])
    flags = red_flags(output, errors, record.get("repro_branch"))
    branch = output.get("branch")
    check = output.get("pre_review_check") or {}
    tests = output.get("tests") or {}
    lines = [f"# Review packet: {ticket}", ""]
    if record.get("dry_run"):
        lines += ["> **DRY RUN.** No Devin session ran. This only shows the packet's shape.", ""]
    facts = [f"[JIRA]({JIRA}/{ticket})", f"[Devin session]({record.get('url')})"]
    if branch:
        facts.append(f"[branch on the fork](https://github.com/{fork}/tree/{branch})")
    if record.get("repro_branch"):
        facts.append(f"[the backlog check's failing test](https://github.com/{fork}/tree/{record['repro_branch']})")
    if record.get("acus_consumed") is not None:
        facts.append(f"{record['acus_consumed']:g} ACUs")
    lines += [" · ".join(facts), "",
              f"**Devin's outcome:** `{output.get('outcome')}` with {output.get('confidence', '?')} confidence", "",
              f"> {output.get('summary', '')}", ""]
    if flags:
        lines += [f"## Red flags ({len(flags)})", "", "Where Devin's claims and its evidence disagree. "
                  "Resolve each one before you sign.", ""] + [f"- {f}" for f in flags] + [""]
    else:
        lines += ["## Red flags (0)", "", "Devin's claims and its evidence agree. That makes the review faster; "
                  "it doesn't make the change right.", ""]
    if output.get("questions_for_human"):
        lines += ["## Devin is asking you", ""] + [f"- {q}" for q in output["questions_for_human"]] + [""]

    lines += ["## Claims and evidence", "", "| Devin says | Evidence |", "|---|---|"]
    if output.get("root_cause"):
        lines.append(f"| Root cause: {output['root_cause']} | Read the diff |")
    reproduced = output.get("reproduced") or {}
    lines.append(f"| Reproduced: `{reproduced.get('status', 'no')}` | {reproduced.get('evidence') or 'none given'} |")
    for test in tests.get("ran") or []:
        lines.append(f"| `{test.get('command')}` → **{test.get('result')}** | {test.get('note') or 'run it yourself'} |")
    lines.append(f"| Pre-review check: {'ran' if check.get('ran') else 'not run'}, "
                 f"{'blocked' if check.get('blocked') else 'not blocked'} | "
                 + ("; ".join(f"{w['rule']}: {w['why_acceptable']}" for w in check.get("warnings_explained") or [])
                    or "no warnings explained") + " |")
    lines += ["", f"**Tests added:** {', '.join(tests.get('added') or []) or 'none'}  ",
              f"**Files changed:** {', '.join(f'`{f}`' for f in output.get('files_changed') or []) or 'none listed'}"]
    if output.get("risk_notes"):
        lines += ["", "## Look hardest at", "", output["risk_notes"]]
    if output.get("outcome") == "ready_for_review":
        lines += ["", "## Before you sign", ""] + verify_steps(output, fork, flags)
    if output.get("friction"):
        lines += ["", "## What slowed Devin down", ""]
        lines += [f"- **{f['category']}**: {f['detail']}" for f in output["friction"]]
    return "\n".join(lines).rstrip() + "\n", flags


def pr_description(record, output):
    ticket = output.get("ticket", record["ticket"])
    tests = output.get("tests") or {}
    ran = [t for t in tests.get("ran") or [] if t.get("result") == "pass"]
    lines = ["## Description", "", output.get("summary", "")]
    if output.get("root_cause"):
        lines += ["", f"**Root cause:** {output['root_cause']}"]
    if tests.get("added") or ran:
        lines += ["", "**Tests:** added " + (", ".join(f"`{t}`" for t in tests.get("added") or []) or "none")
                  + (". Ran " + ", ".join(f"`{t['command']}`" for t in ran) + "; all pass." if ran else ".")]
    lines += ["", f"JIRA: {JIRA}/{ticket}", "",
              "Prepared with help from Devin, an AI coding agent; each commit carries an `Assisted-By` trailer. "
              "I reviewed and tested the change myself and am accountable for it.", "", FINERACT_CHECKLIST]
    text = "\n".join(lines)
    if record.get("dry_run"):
        text = "<!-- DRY RUN: no Devin session ran. Don't submit this. -->\n" + text
    return text


def queue(items, run_id):
    lines = [f"# Review queue: {run_id}", ""]
    if any(record.get("dry_run") for record, *_ in items):
        lines += ["> **DRY RUN.** No Devin session ran.", ""]
    lines += ["Each packet puts what Devin claims next to the evidence and lists what to check before you sign. "
              "Branches with no red flags come first: they should be the quickest to review.", ""]
    for outcome, heading in QUEUE:
        group = sorted((i for i in items if i[1].get("outcome") == outcome), key=lambda i: len(i[3]))
        if not group:
            continue
        lines += [f"## {heading} ({len(group)})", "", "| Ticket | Red flags | Confidence | Summary |", "|---|---|---|---|"]
        for record, output, _, flags in group:
            ticket = record["ticket"]
            lines.append(f"| [{ticket}]({ticket}.md) | {len(flags)} | {output.get('confidence', '?')} "
                         f"| {output.get('summary', '')} |")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("run_dir")
    p.add_argument("--config")
    args = p.parse_args(argv)
    run_dir = pathlib.Path(args.run_dir)
    fork = cfg.load(args.config)["fineract"]["fork_repo"]
    fixes = finished_fixes(run_dir)
    if not fixes:
        raise SystemExit(f"No finished fix sessions with a structured result in {run_dir / 'sessions.jsonl'}. "
                         "The baseline arm asks for none, so it has no packets.")
    out = run_dir / "packets"
    out.mkdir(exist_ok=True)
    items = []
    for record, output, errors in fixes:
        text, flags = packet(record, output, errors, fork)
        (out / f"{record['ticket']}.md").write_text(text)
        draft = out / f"{record['ticket']}.pr.md"
        if output.get("outcome") == "ready_for_review" and not flags:
            draft.write_text(pr_description(record, output))
        elif draft.exists():
            draft.unlink()  # a draft from an earlier, cleaner report would no longer be true
        items.append((record, output, errors, flags))
    index = queue(items, run_dir.name)
    (out / "README.md").write_text(index)
    print(index)


if __name__ == "__main__":
    main()
