---
name: fineract-bug-reproduction
description: Decide whether a reported Apache Fineract bug (FINERACT-####) still happens on the current develop branch, and leave evidence either way. Reproduced bugs get a failing test pushed to the fork; bugs that no longer happen get the commit that most likely fixed them. Never fixes anything. Use for the backlog check in the devin-at-fineract deployment.
---

# Fineract bug reproduction

Many open bugs in an old backlog are already fixed, were never bugs, or can't be acted on without
more information. Maintainers can't tell which without spending their own time. Your job is to find
out cheaply and leave evidence a maintainer can trust in one glance.

**Do not fix the bug.** Don't change production code at all. The only code you write is a test.
Never comment on JIRA or open pull requests; the submitter posts what you find.

## Repositories on your machine

| Path | What it is |
| --- | --- |
| `~/repos/fineract` | The submitter's fork. `origin` is the fork, `upstream` is apache/fineract. |
| `~/repos/devin-at-fineract` | This deployment kit. |

Read `AGENTS.md` in Fineract first, and use `@skills:fineract-testing` to choose and write the test.

## 1. Start from the pilot's starting point

Branch from the fork's `develop`, which a person brought up to date with Fineract's just before the pilot
and leaves alone until it ends, so every session tests the same code. Fetch `upstream` too, for step 2.

```bash
cd ~/repos/fineract
git fetch origin develop
git fetch upstream develop
git switch -c devin/repro/<TICKET> origin/develop
```

## 2. Look for an existing fix first (cheap)

- `git log --oneline upstream/develop --grep '<TICKET>'`
- For each class, endpoint or error message named in the ticket, check recent history:
  `git log --oneline --since=<ticket created date> upstream/develop -- <path>`, and `git log -S'<snippet>'`.

A commit that names the ticket or changes the exact code path is a strong lead. Keep it, but still test.

## 3. Write the smallest test that shows the reported behaviour

1. Restate the ticket as one sentence: expected behaviour, actual behaviour.
2. Write one test, in the module the ticket points at, that asserts the **expected** behaviour. Prefer
   a unit test. Name it after the ticket, for example `testFineract1234InterestRoundingAfterReschedule`.
3. Run only that test: `./gradlew :<module>:test --tests <TestClass>`.

## 4. Decide

| What happened | Verdict |
| --- | --- |
| The test fails, and the failure matches what the ticket describes | `reproduced` |
| The test passes on current develop | `not_reproduced`; put the most likely fixing commit in `likely_fixed_by` |
| Only an API call against a running server can show it, and the prompt doesn't allow the test stack | `needs_live_instance`; describe the exact request that would show it |
| The ticket doesn't say enough to write a test | `needs_info`; list the exact questions in `questions_for_reporter` |
| The code and docs show the behaviour is intended | `not_a_bug`; cite the file and line. Use this rarely, and only with evidence |

A test that fails for a different reason than the ticket describes is not a reproduction. Fix the test.

## 5. Push the evidence

For `reproduced` and `not_reproduced`, commit only the test:

- First line: `<TICKET>: Add test for <the reported behaviour>`
- Body: the command you ran and its result.
- Last line: the `Assisted-By:` line from the prompt (`Assisted-By: Devin` if it gives none)

Then `git push origin HEAD`. A reproduced bug's branch becomes the starting point for its fix.

## 6. Report

End with the structured output. `summary` is read by maintainers in JIRA, so write it as one plain
sentence. Put the failing assertion or the passing result in `evidence.output`, copied exactly. Stop
as soon as the verdict is clear; this check is meant to be cheap.
