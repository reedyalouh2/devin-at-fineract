# 4. A bug's journey

This page follows one bug through all eight steps. The bug, FINERACT-9901 ("daily interest comes out one
cent high"), is **made up**, and so are Devin's results. The scripts and the formats are real: every
excerpt below comes from [`examples/`](../examples/README.md), which those scripts generated.

```mermaid
sequenceDiagram
    participant P as Me (the accountable person)
    participant D as Devin
    participant F as Fineract maintainers
    Note over P: 1. Find: choose open bugs worth fixing
    P->>D: 2. Prove: does FINERACT-9901 still happen? (3 ACUs at most)
    D-->>P: Yes. Here is a failing test, on a branch.
    P->>D: 3. Fix it, starting from that test
    Note over D: 4. Check: Fineract's own rules
    D-->>P: 5. Hand over: a branch and a review packet
    Note over P: 6. Verify by hand, become the author, sign
    P->>F: A pull request, disclosed as AI-assisted
    F-->>P: Review comments
    Note over P: 7. Learn: approve lessons from the comments
    P->>D: Approved lessons, as Knowledge for next time
    Note over P: 8. Count: cost and maintainer time per accepted fix
```

## 1. Find

**Who:** a person, helped by [`discovery/jira_candidates.py`](../discovery/jira_candidates.py).

The script reads open bugs from Fineract's tracker and scores each one, giving its reasons. Clear steps to
reproduce, expected and actual values, and a stack trace all raise a score. It leaves out tickets that are
assigned and recently active, claimed in a comment, already being fixed in an open pull request, or that
look security-related. A person makes the final choice, because choosing work is a judgment about what the
project wants. The choice is saved as a list of tickets.

This step has run for real. On 4 December, 113 of Fineract's 187 open bugs were left out: 72 assigned and
updated in the last 90 days, 30 claimed in a comment, 8 with an open pull request and 3 that looked
security-related. [The shortlist](../discovery/output/jira_candidates.md) ranks the 74 that remain. One of
the 12 with the top score is FINERACT-3315: "Updating a scheduled email campaign fails with 500
(NullPointerException on recurrenceStartDate)".

## 2. Prove

**Who:** Devin, with a spending cap of 3 ACUs. **Told:** [the bug-check prompt](../devin/prompts/reproduce.md),
which ends: "Check whether this bug still happens on the current develop branch. Don't fix it."

Devin branches from the pilot's starting point (the latest code, fixed for the whole pilot), looks for a
commit that already fixed the bug, writes the smallest test that would fail if the bug were real, and runs
it. For FINERACT-9901 the test fails:

> **FINERACT-9901**: Still happens: the schedule rounds each day's interest separately instead of the
> period's total, so a 30-day period can come out one cent high. Failing test on
> `devin/repro/FINERACT-9901`: `expected: <10.00> but was: <10.01>`

That's one row of [the backlog report](../examples/backlog-check/backlog-report.md). The same report shows a
bug that no longer happens, with the test that now passes and the commit that probably fixed it. It also
shows a ticket too vague to test, with the questions to ask its reporter. For each verdict it drafts a
comment for the bug tracker, and a person checks the evidence and posts it. Bugs that still happen and
look small go into [a list for the next step](../examples/backlog-check/fix-candidates.csv), together
with the branch that holds their failing test.

**What the maintainers get, even if nothing is ever fixed:** stale tickets closed with evidence, and real
ones with a failing test attached.

## 3. Fix

**Who:** Devin, with a cap of 8 ACUs. **Told:** [the fix prompt](../devin/prompts/deployed.md), which names
the reproduction branch, and [the fix skill](../.agents/skills/fineract-ticket-to-pr/SKILL.md).

Devin brings the failing test over, confirms it still fails, and makes the smallest change that fixes the
cause. Here the cause is that `DailyInterestCalculator` rounded each day before adding the days up. The
fix rounds once per period, using the loan product's setting. If the ticket had left a business rule
unclear, Devin would stop and ask instead of guessing.

## 4. Check

**Who:** Devin. **Runs:** [the pre-review check](../checks/pre_review_check.py), built from Fineract's rules.

The check reads only the lines Devin changed. Rules that would make Fineract's automated checks fail, or
that `CONTRIBUTING.md` forbids outright, **block**: for example printing to the console instead of logging,
or a commit without an `Assisted-By` line. Softer rules **warn**, and Devin must explain each warning it
leaves in its report. When Devin runs it, the check also compiles the changed modules and runs their style
checks and unit tests, which is why Devin's machine needs Docker. [An example](../examples/pre-review-check/check-report.md)
shows a made-up first attempt blocked five times, then passing once Devin fixed each problem.

## 5. Hand over

**Who:** Devin, to me. **Produces:** [a review packet](../examples/fix-run/packets/FINERACT-9901.md) and
[a draft pull request](../examples/fix-run/packets/FINERACT-9901.pr.md).

The packet's core is a table that puts each claim Devin makes next to its evidence:

| Devin says | Evidence |
| --- | --- |
| Root cause: DailyInterestCalculator rounded each day's interest to two decimals before adding the days up. | Read the diff |
| Reproduced: `failing_test_before_fix` | expected: <10.00> but was: <10.01> |
| `./gradlew :fineract-loan:test --tests LoanScheduleRoundingTest` → **pass** | run it yourself |

Then it lists the steps to check the fix by hand, with commands ready to copy. Take the fix out and watch
the new test fail, then put it back and watch it pass.

This packet has no red flags. [The packet for FINERACT-9904](../examples/fix-run/packets/FINERACT-9904.md),
another made-up fix, has six. Devin said "high confidence", but no test failed before the fix, no test was
added, and the one test it ran failed. The packet puts that at the top, before anyone spends time on the
code. **Devin's claims are checked against its own evidence, and the person who signs reruns that
evidence.**

## 6. Sign and submit

**Who:** me. **Runs:** [`checks/prepare_submission.sh`](../checks/prepare_submission.sh). **Guide:**
[Submitting a fix](guides/submitting-a-fix.md).

After reading every line and running the checks myself, I run one command. It copies Devin's branch,
brings it up to date with Fineract's latest code, and makes me the author of each commit, signed with my
key. The `Assisted-By` line stays, so the AI help is disclosed. Then it runs the stricter version of the
pre-review check, which adds signatures and the ticket's status. It pushes nothing. I claim the ticket on
the tracker, open the pull request with the drafted description, tick the template's boxes myself, and
answer the reviewers myself. No more than three of these are open at any time.

## 7. Learn

**Who:** me, helped by [`pilot/learn_from_reviews.py`](../pilot/learn_from_reviews.py).

Once maintainers have reviewed the pull request, the script reads their comments and leaves out mine and
those from bots. In the example, two maintainers commented:

- "Please also add a unit test for a loan with no interest, not just the daily case." That's a **rule Devin
  had and still missed**: Fineract's guide and its testing skill both ask for tests like that. The report
  suggests making it a line in the fix skill's checklist, where it can't be skipped.
- "Please take the BigDecimal scale from the loan's currency settings instead of hardcoding two decimal
  places." That's a **new lesson**: nothing Devin reads says it. The script drafts
  [a Knowledge entry](../examples/fix-run/knowledge-drafts/review-lesson-money-and-rounding.md).

I edit the draft into one instruction with one example, mark it ready, and upload it. From then on, every
session that touches money arithmetic recalls it. [The full report](../examples/fix-run/learning.md) also
collects what Devin said slowed it down, which becomes fixes to its machine.

## 8. Count

**Who:** a script, [`pilot/score.py`](../pilot/score.py), reading the run's log and my review notes.

The scorecard counts what went in (sessions, ACUs including the backlog check, my review minutes) and what
came out (fixes passed, submitted and accepted, and the comments and change requests maintainers had to
write). The numbers that matter are cost, my time and the maintainers' time per accepted fix.
[Measuring success](5-measuring-success.md) explains each row and the fair comparison behind it.

**Next:** [5. Measuring success](5-measuring-success.md)
