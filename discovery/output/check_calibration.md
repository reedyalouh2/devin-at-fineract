# Pre-review check against merged pull requests

_40 most recent merged pull requests on Fineract `develop` at 5a3879187, agent profile, ignoring assisted-by. From checks/calibrate.py._

**Blocked: 0 of 40.** A block here means a rule disagrees with the maintainers.

| Rule | Level | Times | Example |
|---|---|---|---|
| pr-size | warn | 4 | #7122 |
| single-commit-title | warn | 3 | #6976 7ae9e4ab3 |
| tests-touched | warn | 1 | #7104 |
| liquibase | warn | 1 | #6504 |

The `legacy-command-api` rule as first written, a warning on every new line that uses the older command style, raises **99 warnings on 11 of these 40 accepted changes**. As narrowed to what `AGENTS.md` asks (production code in features that already use `CommandDispatcher`), it raises 0.

This measures false alarms only: every change here was accepted, so it can't show what the check catches. It runs the agent profile, which leaves signatures and the ticket's status to `prepare_submission.sh`, and it runs no Gradle task. It leaves out `assisted-by`, which applies only to AI-assisted commits.
