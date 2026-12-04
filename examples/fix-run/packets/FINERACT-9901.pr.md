> **Illustration.** Made-up tickets and results, run through the real scripts to show what this file looks like. Nothing here happened, and links to tickets, sessions, branches and pull requests lead nowhere. See [the examples](../../README.md).

<!-- DRY RUN: no Devin session ran. Don't submit this. -->
## Description

Daily interest is now rounded once per period, using the loan product's rounding setting.

**Root cause:** DailyInterestCalculator rounded each day's interest to two decimals before adding the days up.

**Tests:** added `LoanScheduleRoundingTest#testFineract9901RoundsDailyInterestOnce`. Ran `./gradlew :fineract-loan:test --tests LoanScheduleRoundingTest`, `./gradlew :fineract-loan:test`; all pass.

JIRA: https://issues.apache.org/jira/browse/FINERACT-9901

Prepared with help from Devin, an AI coding agent; each commit carries an `Assisted-By` trailer. I reviewed and tested the change myself and am accountable for it.

## Checklist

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
