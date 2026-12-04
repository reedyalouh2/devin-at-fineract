> **Illustration.** Made-up tickets and results, run through the real scripts to show what this file looks like. Nothing here happened, and links to tickets, sessions, branches and pull requests lead nowhere. See [the examples](../../README.md).

# Review packet: FINERACT-9901

> **DRY RUN.** No Devin session ran. This only shows the packet's shape.

[JIRA](https://issues.apache.org/jira/browse/FINERACT-9901) · [Devin session](https://app.devin.ai/sessions/devin-example0001) · [branch on the fork](https://github.com/your-github-user/fineract/tree/devin/FINERACT-9901-round-daily-interest-once) · [the backlog check's failing test](https://github.com/your-github-user/fineract/tree/devin/repro/FINERACT-9901) · 4.6 ACUs

**Devin's outcome:** `ready_for_review` with high confidence

> Daily interest is now rounded once per period, using the loan product's rounding setting.

## Red flags (0)

Devin's claims and its evidence agree. That makes the review faster; it doesn't make the change right.

## Claims and evidence

| Devin says | Evidence |
|---|---|
| Root cause: DailyInterestCalculator rounded each day's interest to two decimals before adding the days up. | Read the diff |
| Reproduced: `failing_test_before_fix` | expected: <10.00> but was: <10.01> |
| `./gradlew :fineract-loan:test --tests LoanScheduleRoundingTest` → **pass** | run it yourself |
| `./gradlew :fineract-loan:test` → **pass** | run it yourself |
| Pre-review check: ran, not blocked | no warnings explained |

**Tests added:** LoanScheduleRoundingTest#testFineract9901RoundsDailyInterestOnce  
**Files changed:** `fineract-loan/src/main/java/org/apache/fineract/portfolio/loanaccount/loanschedule/domain/DailyInterestCalculator.java`, `fineract-loan/src/test/java/org/apache/fineract/portfolio/loanaccount/loanschedule/domain/LoanScheduleRoundingTest.java`

## Look hardest at

Schedules for products with daily interest change by up to a cent per period. Look for any existing test that expected the old, per-day rounding.

## Before you sign

Run these in your own Fineract checkout (`origin` is the fork, `upstream` is apache/fineract). `$KIT` is where you cloned this kit.

- [ ] **Read every changed line.** You sign it, so you need to be able to explain it.
  ```bash
  git fetch origin devin/FINERACT-9901-round-daily-interest-once
  git diff upstream/develop...FETCH_HEAD
  ```
- [ ] **See the bug without the fix.** Take the fix out, keep the new test, and run it. It should fail for the reason in the ticket.
  ```bash
  git switch --detach FETCH_HEAD
  git diff upstream/develop...FETCH_HEAD -- fineract-loan/src/main/java/org/apache/fineract/portfolio/loanaccount/loanschedule/domain/DailyInterestCalculator.java | git apply -R
  ./gradlew :fineract-loan:test --tests LoanScheduleRoundingTest
  ```
- [ ] **See it fixed.** Put the fix back and run what Devin ran. Everything should pass.
  ```bash
  git reset --hard FETCH_HEAD
  ./gradlew :fineract-loan:test --tests LoanScheduleRoundingTest
  ./gradlew :fineract-loan:test
  ```
- [ ] **Make the commits yours.** This re-authors and signs them, keeps the `Assisted-By` trailer, and checks the JIRA status, signatures and title. It pushes nothing.
  ```bash
  "$KIT"/checks/prepare_submission.sh . devin/FINERACT-9901-round-daily-interest-once "FINERACT-9901: Round daily interest once per period"
  ```
- [ ] **Open the pull request yourself** with the description in `FINERACT-9901.pr.md`, ticking each box only if it's true.
- [ ] **Answer the reviewers yourself.** Devin doesn't comment on apache/fineract.

## What slowed Devin down

- **build**: Spotless needed network access on first use to download its formatter.
