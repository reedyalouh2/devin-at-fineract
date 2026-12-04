"""Build the examples in this folder: each report this deployment produces, on made-up tickets.

    python3 examples/make_examples.py

Nothing in these examples happened. The tickets (FINERACT-9901 to 9904), Devin's results and the
maintainers' comments are invented to show what each report looks like. They go through the same scripts a
real run uses, so the format is exactly what a real run produces. Every Markdown file says so at the top.
"""

import argparse
import csv
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pilot"))
sys.path.insert(0, str(ROOT / "checks"))
import backlog_report  # noqa: E402
import learn_from_reviews  # noqa: E402
import pre_review_check  # noqa: E402
import review_packet  # noqa: E402

FORK = "your-github-user/fineract"
LOAN = "fineract-loan/src/main/java/org/apache/fineract/portfolio/loanaccount/loanschedule/domain"
LOAN_TEST = LOAN.replace("src/main", "src/test")
BANNER = ("> **Illustration.** Made-up tickets and results, run through the real scripts to show what this "
          "file looks like. Nothing here happened, and links to tickets, sessions, branches and pull requests "
          "lead nowhere. See [the examples]({readme}).\n\n")

TICKETS = {
    "FINERACT-9901": {"ticket_key": "FINERACT-9901", "summary": "Daily interest comes out one cent high",
                      "description": "With daily interest, the repayment schedule shows 0.01 more interest than "
                                     "the product's rounding setting gives.", "jira_url": "", "open_prs": ""},
    "FINERACT-9902": {"ticket_key": "FINERACT-9902", "summary": "Wrong savings balance after a reversed deposit",
                      "description": "After reversing a deposit, the running balance still includes it.",
                      "jira_url": "", "open_prs": ""},
    "FINERACT-9903": {"ticket_key": "FINERACT-9903", "summary": "Due date is wrong for some loans",
                      "description": "Some loans show the wrong due date.", "jira_url": "", "open_prs": ""},
    "FINERACT-9904": {"ticket_key": "FINERACT-9904", "summary": "Late-payment fee charged twice",
                      "description": "When an instalment is overdue, the loan shows the late-payment fee twice.",
                      "jira_url": "", "open_prs": ""},
}
CHARGE = "fineract-charge/src/main/java/org/apache/fineract/portfolio/charge/service"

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
    "FINERACT-9904": (1.4, {
        "ticket": "FINERACT-9904", "verdict": "reproduced", "confidence": "high", "fix_size": "small",
        "summary": "Still happens: one overdue instalment gets the late-payment fee twice.",
        "evidence": {"branch": "devin/repro/FINERACT-9904",
                     "test": "LateFeeJobTest#testFineract9904ChargesLateFeeOnce",
                     "command": "./gradlew :fineract-charge:test --tests LateFeeJobTest",
                     "output": "expected: <1> but was: <2>"},
        "affected_code": [f"{CHARGE}/LateFeeJob.java"],
        "friction": []}),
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
    "ticket": "FINERACT-9904", "outcome": "ready_for_review", "confidence": "high",
    "summary": "The late-payment fee is now charged once instead of twice.",
    "root_cause": "The fee job ran for both the instalment and the loan.",
    "branch": "devin/FINERACT-9904-charge-late-fee-once",
    "proposed_pr_title": "FINERACT-9904: Charge the late-payment fee once",
    "commits": [{"sha": "0000000", "subject": "Fix late fee"}],
    "files_changed": [f"{CHARGE}/LateFeeJob.java"],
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


def records(run_id, arm, results, repro_branches=None):
    """Started and finished log lines for each (ticket, ACUs, result), as run_tickets.py writes them."""
    lines = []
    for i, (ticket, acus, result) in enumerate(results, 1):
        started = {"event": "started", "run_id": run_id, "arm": arm, "ticket": ticket,
                   "session_id": f"devin-example{i:04d}", "url": f"https://app.devin.ai/sessions/devin-example{i:04d}",
                   "started_at": f"2026-12-10T09:{i:02d}:00+00:00", "acu_cap": 3 if arm == "reproduce" else 8,
                   "dry_run": True, "api": "v3", "title": f"{ticket} [{arm}]", "tags": ["fineract", arm, ticket],
                   "knowledge_ids": ["note-example-1"], "structured_output_requested": True,
                   "repro_branch": (repro_branches or {}).get(ticket)}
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


# A made-up first attempt at FINERACT-9904 and the version after Devin fixed what the check blocked.
LATE_FEE_JOB = f"{CHARGE}/LateFeeJob.java"
LATE_FEE_TEST = f"{CHARGE.replace('src/main', 'src/test')}/LateFeeJobTest.java"
JOB_HEAD = """package org.apache.fineract.portfolio.charge.service;

import java.util.List;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;

@Slf4j
@RequiredArgsConstructor
public class LateFeeJob {

    private final LateFeeCharger charger;

    public void run(List<Instalment> overdue) {
        for (Instalment instalment : overdue) {
"""
JOB_TAIL = """        }
    }
}
"""
JOB_BEFORE = JOB_HEAD + """            charger.charge(instalment);
            charger.charge(instalment.getLoan());
""" + JOB_TAIL
JOB_FIRST_TRY = JOB_HEAD + """            try {
                charger.charge(instalment);
            } catch (NullPointerException e) {
                System.out.println("No loan for " + instalment.getId());
            }
            log.info("Charged the late fee for " + instalment.getId());
""" + JOB_TAIL
JOB_FIXED = JOB_HEAD + """            if (instalment.getLoan() == null) {
                log.warn("Instalment {} has no loan, so no late fee was charged", instalment.getId());
                continue;
            }
            charger.charge(instalment);
            log.info("Charged the late fee for instalment {}", instalment.getId());
""" + JOB_TAIL
TEST_FIXED = """package org.apache.fineract.portfolio.charge.service;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.util.List;
import org.junit.jupiter.api.Test;

class LateFeeJobTest {

    @Test
    void testFineract9904ChargesTheLateFeeOnce() {
        RecordingCharger charger = new RecordingCharger();
        new LateFeeJob(charger).run(List.of(Instalment.overdueOn(new Loan())));
        assertEquals(1, charger.charges());
    }
}
"""


def check_example(out):
    """Run the real pre-review check, as Devin runs it, on a made-up change: first as written, then after
    fixing what it blocked. A small throwaway git repository stands in for Fineract."""
    env = {**os.environ, "GIT_AUTHOR_NAME": "Devin (example)", "GIT_AUTHOR_EMAIL": "devin@example.org",
           "GIT_COMMITTER_NAME": "Devin (example)", "GIT_COMMITTER_EMAIL": "devin@example.org",
           "GIT_AUTHOR_DATE": "2026-12-10T09:00:00Z", "GIT_COMMITTER_DATE": "2026-12-10T09:00:00Z"}
    with tempfile.TemporaryDirectory() as tmp:
        repo = pathlib.Path(tmp)

        def git(*args):
            return subprocess.run(["git", "-C", str(repo), "-c", "commit.gpgsign=false", *args], env=env,
                                  check=True, capture_output=True, text=True).stdout

        def write(path, text):
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(text)

        git("init", "-q", "-b", "develop")
        write(LATE_FEE_JOB, JOB_BEFORE)
        git("add", "-A")
        git("commit", "-q", "-m", "The code before the fix")
        attempts = []
        for branch, job, test, message in (
                ("first-try", JOB_FIRST_TRY, None, "Fix late fee"),
                ("fixed", JOB_FIXED, TEST_FIXED, "FINERACT-9904: Charge the late-payment fee once\n\n"
                                                 "Assisted-By: Devin")):
            git("switch", "-q", "-c", branch, "develop")
            write(LATE_FEE_JOB, job)
            if test:
                write(LATE_FEE_TEST, test)
            git("add", "-A")
            git("commit", "-q", "-m", message)
            report = pre_review_check.run_checks(str(repo), "develop", branch, "agent")
            diff = git("diff", "--no-color", "--stat", "--patch", "develop..." + branch)
            attempts.append((git("log", "-1", "--format=%B", branch).strip(), diff, report))

    (first_message, first_diff, first), (fixed_message, fixed_diff, fixed) = attempts
    blocks = [f for f in first["findings"] if f["level"] == "block"]
    lines = ["# The pre-review check catching a made-up change", "",
             "Devin's first attempt at FINERACT-9904, the late-payment fee charged twice, as the real check "
             "sees it. Devin runs the check before it hands anything over, so a person only ever sees the "
             "second version.", "",
             f"## First attempt: blocked {len(blocks)} times", "",
             "The commit message:", "", "```text", first_message, "```", "", "The change:", "",
             "```diff", first_diff.rstrip(), "```", "",
             "What the check says, each rule with the file in Fineract it comes from:", "",
             "```text", pre_review_check.render(first), "```", "",
             "## After Devin fixed what it blocked", "",
             "The commit message:", "", "```text", fixed_message, "```", "", "The change:", "",
             "```diff", fixed_diff.rstrip(), "```", "", "```text", pre_review_check.render(fixed), "```", "",
             "This runs in `agent` mode, as Devin does. When the person who signs runs it in `submit` mode, it "
             "also checks every commit's signature and that FINERACT-9904 is Open or In Progress in JIRA. "
             "With `--gradle --gradle-tests`, Devin's run also compiles the module, checks its style and runs "
             "its unit tests; this example skips that, since there is no real Fineract here to build."]
    folder = out / "pre-review-check"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "check-report.md").write_text("\n".join(lines) + "\n")


def build(out):
    backlog = out / "backlog-check"
    write_log(backlog, records("backlog-check", "reproduce", [(t, acus, r) for t, (acus, r) in BACKLOG.items()]))
    pairs = backlog_report.results(backlog)
    (backlog / "backlog-report.md").write_text(backlog_report.to_markdown(backlog.name, pairs, FORK))
    with (backlog / "fix-candidates.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=backlog_report.TICKET_COLUMNS, lineterminator="\n")
        writer.writeheader()
        candidates = backlog_report.fix_candidates(pairs, TICKETS)
        writer.writerows(candidates)
    repro_branches = {c["ticket_key"]: c["repro_branch"] for c in candidates}  # the fix run starts from these

    fixes = out / "fix-run"
    write_log(fixes, records("fix-run", "deployed", [("FINERACT-9901", 4.6, CLEAN_FIX), ("FINERACT-9904", 6.9, FLAGGED_FIX)],
                             repro_branches))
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
                                       "deployed,FINERACT-9904,no,6,no,,no,red flags: no failing test\n")
    learn_from_reviews.learn(fixes, ExampleGitHub())
    shutil.rmtree(fixes / "cache", ignore_errors=True)

    check_example(out)

    for path in sorted(out.rglob("*.md")):
        if path.name != "README.md" or path.parent != out:
            label(path, out)
    return sorted(p.relative_to(out) for p in out.rglob("*")
                  if p.is_file() and p.suffix not in (".py", ".pyc") and "__pycache__" not in p.parts)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--out", default=str(pathlib.Path(__file__).resolve().parent))
    args = p.parse_args(argv)
    for path in build(pathlib.Path(args.out)):
        print(path)


if __name__ == "__main__":
    main()
