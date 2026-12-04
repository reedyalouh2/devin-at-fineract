# Bug shortlist: Apache Fineract, 4 December 2026

_From discovery/jira_candidates.py: open bugs in Fineract's tracker, scored by how ready each is for an agent to reproduce and fix. Choosing which to work on stays a person's call. Nobody is named: a ticket is only marked as taken._

**187 open bugs** were read. **113** were left out, so nobody's work is duplicated and no security problem is fixed in public. **74** remain.

| Left out because | Bugs |
|---|---|
| Assigned to someone, and updated in the last 90 days | 72 |
| Someone said in a recent comment that they're working on it | 30 |
| An open pull request already mentions it | 8 |
| Looks security-related, so it goes through SECURITY.md instead | 3 |

## The 25 highest-scoring candidates

| Score | Ticket | Summary | Why |
|---|---|---|---|
| 4 | [FINERACT-3358](https://issues.apache.org/jira/browse/FINERACT-3358) | Validate recurrenceStartDate format in email campaign create and update APIs | has steps, expected/actual behaviour or a stack trace; names a class, file or endpoint; description is detailed but not sprawling |
| 4 | [FINERACT-3353](https://issues.apache.org/jira/browse/FINERACT-3353) | Images API accepts non-image files and stores images with the wrong type | has steps, expected/actual behaviour or a stack trace; names a class, file or endpoint; description is detailed but not sprawling |
| 4 | [FINERACT-3315](https://issues.apache.org/jira/browse/FINERACT-3315) | Updating a scheduled email campaign fails with 500 (NullPointerException on recurrenceStartDate) | has steps, expected/actual behaviour or a stack trace; names a class, file or endpoint; description is detailed but not sprawling |
| 4 | [FINERACT-3212](https://issues.apache.org/jira/browse/FINERACT-3212) | Normalize underscore regional locales consistently in localized date parsing | has steps, expected/actual behaviour or a stack trace; names a class, file or endpoint; description is detailed but not sprawling |
| 4 | [FINERACT-3228](https://issues.apache.org/jira/browse/FINERACT-3228) | POST /loans with loanType glim and no totalLoan fails with a generic 403 instead of a 400 validation error | has steps, expected/actual behaviour or a stack trace; names a class, file or endpoint; description is detailed but not sprawling |
| 4 | [FINERACT-3319](https://issues.apache.org/jira/browse/FINERACT-3319) | Share account undo approval and reject don't check the account status, so an active or closed account can be moved back to pending or rejected | has steps, expected/actual behaviour or a stack trace; names a class, file or endpoint; description is detailed but not sprawling |
| 4 | [FINERACT-3198](https://issues.apache.org/jira/browse/FINERACT-3198) | Closing a fixed deposit with "reinvest principal only" (onAccountClosureId 400) reinvests the interest too | has steps, expected/actual behaviour or a stack trace; names a class, file or endpoint; description is detailed but not sprawling |
| 4 | [FINERACT-2820](https://issues.apache.org/jira/browse/FINERACT-2820) | Fiscal compounding boundaries use the wrong year around February | has steps, expected/actual behaviour or a stack trace; names a class, file or endpoint; description is detailed but not sprawling |
| 4 | [FINERACT-2975](https://issues.apache.org/jira/browse/FINERACT-2975) | DatabaseSpecificSQLGenerator.castChar truncates values to one character on PostgreSQL, breaking interest rate chart incentive code values | has steps, expected/actual behaviour or a stack trace; names a class, file or endpoint; description is detailed but not sprawling |
| 4 | [FINERACT-2778](https://issues.apache.org/jira/browse/FINERACT-2778) | Financial activity account update rejects cashAtTeller and cashAtMainVault, which create accepts | has steps, expected/actual behaviour or a stack trace; names a class, file or endpoint; description is detailed but not sprawling |
| 4 | [FINERACT-2622](https://issues.apache.org/jira/browse/FINERACT-2622) | Values not sorted correctly in report output | has steps, expected/actual behaviour or a stack trace; names a class, file or endpoint; description is detailed but not sprawling |
| 4 | [FINERACT-2818](https://issues.apache.org/jira/browse/FINERACT-2818) | Quarterly and half-year posting skip an equal period-end date | has steps, expected/actual behaviour or a stack trace; names a class, file or endpoint; description is detailed but not sprawling |
| 3 | [FINERACT-3226](https://issues.apache.org/jira/browse/FINERACT-3226) | SMS template creation fails with HTTP 500 error | has steps, expected/actual behaviour or a stack trace; description is detailed but not sprawling |
| 3 | [FINERACT-1543](https://issues.apache.org/jira/browse/FINERACT-1543) | System is reducing the number of payments after rescheduling when the loan has late payment | has steps, expected/actual behaviour or a stack trace; description is detailed but not sprawling |
| 3 | [FINERACT-2143](https://issues.apache.org/jira/browse/FINERACT-2143) | Dynamic loan product prepayment results mismatching Schedule and accounting | has steps, expected/actual behaviour or a stack trace; description is detailed but not sprawling |
| 3 | [FINERACT-1403](https://issues.apache.org/jira/browse/FINERACT-1403) | Advance repayment issue after loan rescheduling | has steps, expected/actual behaviour or a stack trace; description is detailed but not sprawling |
| 3 | [FINERACT-1952](https://issues.apache.org/jira/browse/FINERACT-1952) | Writing off a loan is not creating properly the final accrual transaction and journal entries | has steps, expected/actual behaviour or a stack trace; description is detailed but not sprawling |
| 3 | [FINERACT-1287](https://issues.apache.org/jira/browse/FINERACT-1287) | Original schedule does not reflect the original disbursements | has steps, expected/actual behaviour or a stack trace; names a class, file or endpoint; description is detailed but not sprawling; old and quiet: check it isn't already fixed |
| 2 | [FINERACT-2849](https://issues.apache.org/jira/browse/FINERACT-2849) | Fetch loan repayment schedule together with the loan in COB and office loan lists | names a class, file or endpoint; description is detailed but not sprawling |
| 2 | [FINERACT-3332](https://issues.apache.org/jira/browse/FINERACT-3332) | Tenant datasource does not inherit transactionIsolation from the configured datasource | names a class, file or endpoint; description is detailed but not sprawling |
| 2 | [FINERACT-3323](https://issues.apache.org/jira/browse/FINERACT-3323) | Fixed and recurring deposits reject valid terms when the product mixes months and years | names a class, file or endpoint; description is detailed but not sprawling |
| 2 | [FINERACT-3232](https://issues.apache.org/jira/browse/FINERACT-3232) | GET /glaccounts?fetchRunningBalance=true returns HTTP 500 on PostgreSQL (GROUP BY ... DESC) | names a class, file or endpoint; description is detailed but not sprawling |
| 2 | [FINERACT-3197](https://issues.apache.org/jira/browse/FINERACT-3197) | Legacy command failure webhooks are sent without status and response | names a class, file or endpoint; description is detailed but not sprawling |
| 2 | [FINERACT-2959](https://issues.apache.org/jira/browse/FINERACT-2959) | Requests are answered with HTTP 500 after 20 s when the database is down; should be 503 with Retry-After | names a class, file or endpoint; description is detailed but not sprawling |
| 2 | [FINERACT-2955](https://issues.apache.org/jira/browse/FINERACT-2955) | Prorated tax on a partially paid loan charge is posted to the GL without rounding to the currency's scale | names a class, file or endpoint; description is detailed but not sprawling |

**How the score works:** 2 points for steps to reproduce, expected and actual behaviour, or a stack trace; 1 for naming a class, file or endpoint; 1 for a detailed description, or minus 1 for a thin one; minus 2 if it sounds like a feature or a refactor; minus 1 if it's old and quiet, because it may already be fixed. Only the 60 highest-scoring candidates were checked for open pull requests.
