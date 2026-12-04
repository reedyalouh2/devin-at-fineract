"""Build the examples in this folder: each report this deployment produces, on made-up tickets.

    python3 examples/make_examples.py

Nothing in these examples happened. The tickets (FINERACT-99xx), Devin's results and the maintainers'
comments are invented to show what each report looks like. They go through the same scripts a real run
uses, so the format is exactly what a real run produces. Every file says so at the top.
"""

import argparse
import csv
import json
import os
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pilot"))
import backlog_report  # noqa: E402
import learn_from_reviews  # noqa: E402
import review_packet  # noqa: E402

FORK = "your-github-user/fineract"
LOAN = "fineract-loan/src/main/java/org/apache/fineract/portfolio/loanaccount/loanschedule/domain"
LOAN_TEST = LOAN.replace("src/main", "src/test")
BANNER = ("> **Illustration.** Made-up tickets and results, run through the real scripts to show what this "
          "file looks like. Nothing here happened. See [the examples]({readme}).\n\n")

TICKETS = {
    "FINERACT-9901": {"ticket_key": "FINERACT-9901", "summary": "Daily interest comes out one cent high",
                      "description": "With daily interest, the repayment schedule shows 0.01 more interest than "
                                     "the product's rounding setting gives.", "jira_url": "", "open_prs": ""},
    "FINERACT-9902": {"ticket_key": "FINERACT-9902", "summary": "Wrong savings balance after a reversed deposit",
                      "description": "After reversing a deposit, the running balance still includes it.",
                      "jira_url": "", "open_prs": ""},
    "FINERACT-9903": {"ticket_key": "FINERACT-9903", "summary": "Due date is wrong for some loans",
                      "description": "Some loans show the wrong due date.", "jira_url": "", "open_prs": ""},
}

BACKLOG = {  # what Devin's backlog check reports for each ticket, and the ACUs it spent
    "FINERACT-9901": (1.8, {
        "ticket": "FINERACT-9901", "verdict": "reproduced", "confidence": "high", "fix_size": "small",
        "summary": "Still happens: the schedule rounds each day's interest separately instead of the period's "
                   "total, so a 30-day period can come out one cent high.",
        "evidence": {"branch": "devin/repro/FINERACT-9901",
                     "test": "LoanScheduleRoundingTest#testFineract9901RoundsDailyInterestOnce",
                     "command": "./gradlew :fineract-loan:test --tests LoanScheduleRoundingTest",
                     "output": "expected: <10.00> but was: <10.01>"},
        "affected_code": [f"{LOAN}/DailyInterestCalculator.java"],
        "friction": [{"category": "build", "detail": "The first compile waited 9 minutes for Testcontainers to "
                                                      "download PostgreSQL. A warm machine snapshot avoids this."}]}),
    "FINERACT-9902": (1.2, {
        "ticket": "FINERACT-9902", "verdict": "not_reproduced", "confidence": "medium",
        "summary": "No longer happens: a test of the reported case passes on today's code.",
        "evidence": {"branch": "devin/repro/FINERACT-9902",
                     "test": "SavingsReversalBalanceTest#testFineract9902BalanceAfterReversal",
                     "command": "./gradlew :fineract-savings:test --tests SavingsReversalBalanceTest",
                     "output": "1 test completed, 0 failed"},
        "likely_fixed_by": {"commit": "0000000", "subject": "(a made-up commit)",
                            "reason": "It changed how a reversal recomputes the running balance, the code path "
                                      "the ticket describes."},
        "friction": []}),
    "FINERACT-9903": (0.6, {
        "ticket": "FINERACT-9903", "verdict": "needs_info", "confidence": "high",
        "summary": "Can't test yet: the ticket doesn't say which loan settings or which screen showed the wrong date.",
        "questions_for_reporter": ["Which loan product was it, or its repayment frequency and grace period?",
                                   "Where did you see the wrong date, and which date did you expect?"],
        "friction": [{"category": "ticket", "detail": "No steps to reproduce and no example values."}]}),
}

CLEAN_FIX = {
    "ticket": "FINERACT-9901", "outcome": "ready_for_review", "confidence": "high",
    "summary": "Daily interest is now rounded once per period, using the loan product's rounding setting.",
    "root_cause": "DailyInterestCalculator rounded each day's interest to two decimals before adding the days up.",
    "branch": "devin/FINERACT-9901-round-daily-interest-once",
    "proposed_pr_title": "FINERACT-9901: Round daily interest once per period",
    "commits": [{"sha": "0000000", "subject": "FINERACT-9901: Round daily interest once per period"}],
    "files_changed": [f"{LOAN}/DailyInterestCalculator.java", f"{LOAN_TEST}/LoanScheduleRoundingTest.java"],
    "reproduced": {"status": "failing_test_before_fix", "evidence": "expected: <10.00> but was: <10.01>"},
    "tests": {"added": ["LoanScheduleRoundingTest#testFineract9901RoundsDailyInterestOnce"],
              "ran": [{"command": "./gradlew :fineract-loan:test --tests LoanScheduleRoundingTest", "result": "pass"},
                      {"command": "./gradlew :fineract-loan:test", "result": "pass"}]},
    "pre_review_check": {"ran": True, "blocked": False, "blocking_rules": [], "warnings_explained": []},
    "risk_notes": "Schedules for products with daily interest change by up to a cent per period. Look for any "
                  "existing test that expected the old, per-day rounding.",
    "questions_for_human": [],
    "friction": [{"category": "build", "detail": "Spotless needed network access on first use to download its "
                                                 "formatter."}],
}
FLAGGED_FIX = {
    "ticket": "FINERACT-9905", "outcome": "ready_for_review", "confidence": "high",
    "summary": "The late-payment fee is now charged once instead of twice.",
    "root_cause": "The fee job ran for both the instalment and the loan.",
    "branch": "devin/FINERACT-9905-charge-late-fee-once",
    "proposed_pr_title": "FINERACT-9905: Charge the late-payment fee once",
    "commits": [{"sha": "0000000", "subject": "Fix late fee"}],
    "files_changed": ["fineract-charge/src/main/java/org/apache/fineract/portfolio/charge/service/LateFeeJob.java"],
    "reproduced": {"status": "manually", "evidence": "Called the API and saw two fees."},
    "tests": {"added": [], "ran": [{"command": "./gradlew :fineract-charge:test", "result": "fail",
                                    "note": "Devin says ChargeCalculationTest was already failing."}]},
    "pre_review_check": {"ran": True, "blocked": False, "blocking_rules": [], "warnings_explained": []},
    "friction": [],
}

PR_URL = "https://github.com/apache/fineract/pull/99001"
COMMENTS = {  # invented maintainer comments on the submitted fix for FINERACT-9901
    "pr": {"number": 99001, "user": {"login": "you"}, "merged_at": "2026-12-20T10:00:00Z"},
    "raw": {
        "reviews": [
            {"user": {"login": "maintainer-1"}, "state": "CHANGES_REQUESTED", "html_url": PR_URL + "#review-1",
             "body": "Please take the BigDecimal scale from the loan's currency settings instead of hardcoding two "
                     "decimal places. Some currencies use none."},
            {"user": {"login": "maintainer-1"}, "state": "APPROVED", "html_url": PR_URL + "#review-2",
             "body": "LGTM"}],
        "review_comments": [
            {"user": {"login": "maintainer-2"}, "path": "DailyInterestCalculator.java",
             "html_url": PR_URL + "#discussion-1",
             "body": "Please also add a unit test for a loan with no interest, not just the daily case."}],
        "issue_comments": [
            {"user": {"login": "you"}, "html_url": PR_URL + "#comment-1",
             "body": "Thanks, I changed the scale to come from the currency."}],
    },
}


class ExampleGitHub:
    """Serves the invented comments above, the way GitHub's API would."""

    def get(self, path, params=None):
        return COMMENTS["pr"], {}

    def paginate(self, path, params=None, max_pages=1000):
        kind = ("issue_comments" if "/issues/" in path else "reviews" if path.endswith("/reviews")
                else "review_comments")
        return iter(COMMENTS["raw"][kind])


def records(run_id, arm, results):
    """Started and finished log lines for each (ticket, ACUs, result), as run_tickets.py writes them."""
    lines = []
    for i, (ticket, acus, result) in enumerate(results, 1):
        started = {"event": "started", "run_id": run_id, "arm": arm, "ticket": ticket,
                   "session_id": f"devin-example{i:04d}", "url": f"https://app.devin.ai/sessions/devin-example{i:04d}",
                   "started_at": f"2026-12-10T09:{i:02d}:00+00:00", "acu_cap": 3 if arm == "reproduce" else 8,
                   "dry_run": True, "api": "v3", "title": f"{ticket} [{arm}]", "tags": ["fineract", arm, ticket],
                   "knowledge_ids": ["note-example-1"], "structured_output_requested": True}
        lines += [started, dict(started, event="finished", finished_at=f"2026-12-10T10:{i:02d}:00+00:00",
                                status="blocked", timed_out=False, acus_consumed=acus, pull_requests=[],
                                structured_output=result, structured_output_errors=[], raw={})]
    return lines


def write_log(run_dir, lines):
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "sessions.jsonl").write_text("".join(json.dumps(line, sort_keys=True) + "\n" for line in lines))


def label(path, out):
    """Put the illustration banner at the top of a Markdown file (after the header of a Knowledge draft)."""
    readme = os.path.relpath(out / "README.md", path.parent).replace(os.sep, "/")
    banner = BANNER.format(readme=readme)
    content = path.read_text()
    if content.startswith("---\n"):
        header, _, body = content[4:].partition("\n---\n")
        path.write_text(f"---\n{header}\n---\n{banner}{body}")
    else:
        path.write_text(banner + content)


def build(out):
    backlog = out / "backlog-check"
    write_log(backlog, records("backlog-check", "reproduce", [(t, acus, r) for t, (acus, r) in BACKLOG.items()]))
    pairs = backlog_report.results(backlog)
    (backlog / "backlog-report.md").write_text(backlog_report.to_markdown(backlog.name, pairs, FORK))
    with (backlog / "fix-candidates.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=backlog_report.TICKET_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(backlog_report.fix_candidates(pairs, TICKETS))

    fixes = out / "fix-run"
    write_log(fixes, records("fix-run", "deployed", [("FINERACT-9901", 4.6, CLEAN_FIX), ("FINERACT-9905", 6.9, FLAGGED_FIX)]))
    packets = fixes / "packets"
    packets.mkdir(exist_ok=True)
    items = []
    for record, output, errors in review_packet.finished_fixes(fixes):
        text, flags = review_packet.packet(record, output, errors, FORK)
        (packets / f"{record['ticket']}.md").write_text(text)
        if output["outcome"] == "ready_for_review" and not flags:
            (packets / f"{record['ticket']}.pr.md").write_text(review_packet.pr_description(record, output))
        items.append((record, output, errors, flags))
    (packets / "README.md").write_text(review_packet.queue(items, fixes.name))

    (fixes / "reviews.csv").write_text("arm,ticket,gate_blocked,review_minutes,submitted,pr_url,merged,notes\n"
                                       f"deployed,FINERACT-9901,no,14,yes,{PR_URL},yes,\n"
                                       "deployed,FINERACT-9905,no,6,no,,no,red flags: no failing test\n")
    learn_from_reviews.learn(fixes, ExampleGitHub())
    shutil.rmtree(fixes / "cache", ignore_errors=True)

    for path in sorted(out.rglob("*.md")):
        if path.name != "README.md" or path.parent != out:
            label(path, out)
    return sorted(p.relative_to(out) for p in out.rglob("*") if p.is_file() and p.suffix != ".py")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--out", default=str(pathlib.Path(__file__).resolve().parent))
    args = p.parse_args(argv)
    for path in build(pathlib.Path(args.out)):
        print(path)


if __name__ == "__main__":
    main()
