---
name: Fineract deployment - submission guardrails
trigger_description: When committing, pushing, naming a branch, or preparing a pull request, commit message or JIRA comment for apache/fineract
status: ready
---
These rules hold in every Fineract session, however it was started.

- Push only to the submitter's fork (`origin`). Never open, update or comment on a pull request in
  apache/fineract, and never comment on Apache JIRA. A person submits everything.
- Never sign commits and never change git signing settings. Fineract's CI fails unsigned commits
  (`.github/workflows/verify-commits.yml`); the submitter signs with their own key when they submit.
- Branch names: `devin/<TICKET>-<short-slug>` for a fix, `devin/repro/<TICKET>` for a backlog check. Both
  start from `origin/develop`, the fork's copy of Fineract that stays fixed for the whole pilot.
- Pull request title, and the first line of a single-commit change:
  `FINERACT-<number>: <Upper-case imperative verb> <description>`. CI rejects titles without the
  JIRA key and checks that the ticket is Open or In Progress (`.github/workflows/pr-title-check.yml`).
- End every commit message with the `Assisted-By:` line the session prompt gives, or `Assisted-By: Devin`
  if it gives none. Fineract's AI policy requires the trailer (`CONTRIBUTING.md` > AI Policy).
- Keep changes small. Fineract doesn't accept "code dump" pull requests (`CONTRIBUTING.md` > Pull Requests).
- Before saying a branch is ready, run
  `python3 ~/repos/devin-at-fineract/checks/pre_review_check.py --repo-dir ~/repos/fineract --base origin/develop --profile agent --gradle --gradle-tests`
  and fix everything it blocks.
