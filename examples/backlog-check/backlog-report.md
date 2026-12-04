> **Illustration.** Made-up tickets and results, run through the real scripts to show what this file looks like. Nothing here happened, and links to tickets, sessions, branches and pull requests lead nowhere. See [the examples](../README.md).

# Backlog check: backlog-check

> **DRY RUN.** No Devin session ran. This only shows the report's shape.

Devin checked **4 open bugs** against Fineract's current code, spending **5.0 ACUs** (about 1.2 per bug).

| What Devin found | Bugs | What happens next |
|---|---|---|
| Still happens: a failing test proves it | 2 | Fix it, starting from the test |
| No longer happens: probably already fixed | 1 | Ask the reporter to confirm, then close |
| Needs a running server to show | 0 | A person checks it with the test stack |
| Not enough information to test | 1 | Ask the reporter the questions below |
| Works as designed, with evidence | 0 | A maintainer decides |
| No usable result (failed, timed out or invalid) | 0 | Rerun or drop |

## Still happens: a failing test proves it

| Ticket | What's wrong | Failing test | Fix size |
|---|---|---|---|
| [FINERACT-9901](https://issues.apache.org/jira/browse/FINERACT-9901) | Still happens: the schedule rounds each day's interest separately instead of the period's total, so a 30-day period can come out one cent high. | [devin/repro/FINERACT-9901](https://github.com/your-github-user/fineract/tree/devin/repro/FINERACT-9901) | small |
| [FINERACT-9904](https://issues.apache.org/jira/browse/FINERACT-9904) | Still happens: one overdue instalment gets the late-payment fee twice. | [devin/repro/FINERACT-9904](https://github.com/your-github-user/fineract/tree/devin/repro/FINERACT-9904) | small |

## No longer happens: probably already fixed

| Ticket | Finding | Test that now passes | Likely fixed by |
|---|---|---|---|
| [FINERACT-9902](https://issues.apache.org/jira/browse/FINERACT-9902) | No longer happens: a test of the reported case passes on today's code. | [devin/repro/FINERACT-9902](https://github.com/your-github-user/fineract/tree/devin/repro/FINERACT-9902) | [`0000000`](https://github.com/apache/fineract/commit/0000000) (a made-up commit) |

## Not enough information to test

| Ticket | Finding |
|---|---|
| [FINERACT-9903](https://issues.apache.org/jira/browse/FINERACT-9903) | Can't test yet: the ticket doesn't say which loan settings or which screen showed the wrong date. |

## Comments to post on JIRA

Drafts for you to check against the evidence and post yourself. Devin never posts.

### FINERACT-9901

```
I reproduced this on the current develop branch. A test that shows it, LoanScheduleRoundingTest#testFineract9901RoundsDailyInterestOnce, fails with:

{noformat}
expected: <10.00> but was: <10.01>
{noformat}

The test is on https://github.com/your-github-user/fineract/tree/devin/repro/FINERACT-9901. I'll follow up with a fix unless someone else is on it.

(Checked with help from Devin, an AI coding agent; I reviewed the evidence myself.)
```

### FINERACT-9902

```
I couldn't reproduce this on the current develop branch: a test for the reported behaviour, SavingsReversalBalanceTest#testFineract9902BalanceAfterReversal, passes (https://github.com/your-github-user/fineract/tree/devin/repro/FINERACT-9902). It looks fixed by https://github.com/apache/fineract/commit/0000000: It changed how a reversal recomputes the running balance, the code path the ticket describes. Could the reporter confirm, so the ticket can be closed?

(Checked with help from Devin, an AI coding agent; I reviewed the evidence myself.)
```

### FINERACT-9903

```
I'd like to reproduce this. Could you share:
* Which loan product was it, or its repayment frequency and grace period?
* Where did you see the wrong date, and which date did you expect?

(Checked with help from Devin, an AI coding agent; I reviewed the evidence myself.)
```

### FINERACT-9904

```
I reproduced this on the current develop branch. A test that shows it, LateFeeJobTest#testFineract9904ChargesLateFeeOnce, fails with:

{noformat}
expected: <1> but was: <2>
{noformat}

The test is on https://github.com/your-github-user/fineract/tree/devin/repro/FINERACT-9904. I'll follow up with a fix unless someone else is on it.

(Checked with help from Devin, an AI coding agent; I reviewed the evidence myself.)
```
