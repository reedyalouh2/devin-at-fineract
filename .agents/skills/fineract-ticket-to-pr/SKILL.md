---
name: fineract-ticket-to-pr
description: Take one Apache Fineract JIRA ticket (FINERACT-####) to a review-ready branch on the deployment fork. Reproduce the bug with a failing test, make the smallest fix, pass the pre-review check, push, and report in the structured output. Use for every Fineract ticket sent through the devin-at-fineract deployment.
---

# Fineract ticket to review-ready branch

A person, the submitter, reviews your branch, signs it and opens the pull request on
apache/fineract. Fineract's AI policy makes them accountable for every line, so your job is
to hand over a branch that a careful reviewer can accept quickly, or to say clearly why you
couldn't.

Never open a pull request on apache/fineract, never comment on its pull requests or JIRA
tickets, and never sign commits. The submitter does all three.

## Repositories on your machine

| Path | What it is |
| --- | --- |
| `~/repos/fineract` | The submitter's fork. `origin` is the fork, `upstream` is apache/fineract. |
| `~/repos/devin-at-fineract` | This deployment kit: the pre-review check and this skill. |

Fineract's own guidance applies on top of this skill. Read `AGENTS.md` in the Fineract
repository first. Use `@skills:fineract-testing` for anything about tests and
`@skills:fineract-database` for any Liquibase or schema change.

## 1. Start from the pilot's starting point

Branch from the fork's `develop`, which a person brought up to date with Fineract's just before the pilot
and leaves alone until it ends, so every session starts from the same code. Fetch `upstream` too, to see
whether someone has fixed the ticket since.

```bash
cd ~/repos/fineract
git fetch origin develop
git fetch upstream develop
git switch -c devin/<TICKET>-<short-slug> origin/develop
```

Check the ticket isn't already fixed: `git log --oneline upstream/develop --grep '<TICKET>'`.
The prompt lists any open pull requests that mention the ticket. If either shows the work is
done or in progress, stop and report `already_addressed`.

## 2. Reproduce before you fix

1. Restate the ticket as one sentence: expected behaviour, actual behaviour.
2. If the ticket is ambiguous in a way that changes the fix, stop and report `needs_human`
   with the question in `questions_for_human`. Don't guess at business rules for loans,
   interest or accounting.
3. If the prompt names a reproduction branch, the backlog check already wrote a failing test.
   Bring it over with `git fetch origin <branch>` and `git cherry-pick origin/develop..FETCH_HEAD`,
   then run it and confirm it still fails. Otherwise write a test that fails for the reason in the
   ticket, in the module you will change. Prefer a unit test. Run it and keep the failing line for
   your report: `./gradlew :<module>:test --tests <TestClass>`.
4. If the bug can only be shown through the API, write the integration test but don't start
   the Docker test stack unless the prompt allows it. Report the test as `not_run`.

## 3. Fix

- Make the smallest change that fixes the root cause. Leave unrelated code alone. Fineract
  rejects "code dump" pull requests.
- Follow `CONTRIBUTING.md` > How We Code: no `System.out`, `{}` log placeholders, `@Slf4j`,
  no `@SneakyThrows`, no `@Data` on entities, no empty catch blocks, `assertThrows` in tests.
- For write requests, follow `AGENTS.md` > Command processing.

## 4. Verify

```bash
cd ~/repos/fineract
./gradlew :<module>:spotlessApply
./gradlew :<module>:test --tests <TestClass>
python3 ~/repos/devin-at-fineract/checks/pre_review_check.py \
    --repo-dir ~/repos/fineract --base origin/develop --profile agent --gradle --gradle-tests
```

Fix every BLOCK. You may leave a WARN only if you explain it in `pre_review_check.warnings_explained`.
Compiling needs Docker (`:fineract-querydsl:querydslCodegen` starts PostgreSQL), so if Docker
isn't running, start it rather than skipping the build.

## 5. Commit and push

- One commit, unless a refactor needs to be separate from the fix (`CONTRIBUTING.md` > Pull Requests).
- First line: the pull request title, `<TICKET>: <Upper-case imperative verb> <what changes>`,
  for example `FINERACT-2690: Fix interest rounding on rescheduled loans`.
- Body: the root cause, why this fix, and how you tested it.
- Last line: the `Assisted-By:` line from the prompt (`Assisted-By: Devin` if it gives none).
- `git push origin HEAD`

## 6. Report

End with the structured output the session asks for. Be exact:

- `tests.ran`: list each command you actually ran, with its real result. Never mark a test
  `pass` that you didn't run.
- `confidence`: `high` only if a test failed before your fix and passes after it.
- `friction`: anything about the machine, build or ticket that cost you time. The deployment
  team uses this to fix the setup, so be specific.

Outcomes: `ready_for_review` (branch pushed, pre-review check passes), `needs_human` (a question
only a person can answer), `already_addressed`, `not_reproducible`, `blocked_environment` (the
machine stopped you; say exactly how).
