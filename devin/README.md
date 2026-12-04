# What Devin is given

Devin works from five things: skills, Knowledge, prompts, report formats and its machine. This folder
holds four of them. The skills live in [`.agents/skills/`](../.agents/skills) at the top of the
repository, because that's where Devin looks for them.

| Devin feature | What it is, in plain words | Here |
| --- | --- | --- |
| **Skills** | Step-by-step procedures Devin follows | [Check a bug](../.agents/skills/fineract-bug-reproduction/SKILL.md) and [fix a bug](../.agents/skills/fineract-ticket-to-pr/SKILL.md). Devin also loads Fineract's own two skills, for testing and for database changes. |
| **Knowledge** | Short notes Devin recalls when they're relevant | [`knowledge/`](knowledge) |
| **Prompts** | What each session is told | [`prompts/`](prompts) |
| **Report formats** | The exact shape of what Devin reports, checked on arrival | [`schemas/`](schemas) |
| **Machine** | The computer every session starts from | [`machine-setup.md`](machine-setup.md) and [`machine/verify_machine.sh`](machine/verify_machine.sh) |

## Knowledge: only what Fineract's repository doesn't say

Devin reads Fineract's repository, including `CONTRIBUTING.md` and `AGENTS.md`, so copying those files into
Knowledge would only create a second copy to keep up to date. Knowledge holds what isn't written there.

| Entry | What it says | State |
| --- | --- | --- |
| [`submission-guardrails.md`](knowledge/submission-guardrails.md) | Push only to the fork, never submit or sign, never comment on the tracker, and end every commit with the `Assisted-By` line. It holds even in a session started without the skill, from Slack for example. | Ready |
| [`build-environment.md`](knowledge/build-environment.md) | The build facts the docs miss: Docker to compile, 12 GB of memory, the formatter download | Ready |
| [`review-lessons.md`](knowledge/review-lessons.md) | What Fineract's reviewers keep asking for that isn't written down | Draft, until [`mine_reviews.py`](../discovery/mine_reviews.py) runs and a person writes the lessons |

Each entry starts with a short header: its name, when Devin should recall it, and whether it's `ready` or a
`draft`. Drafts are never uploaded. [`sync_primitives.py`](../pilot/sync_primitives.py) uploads the rest
and saves their ids in `ids.json`, which git ignores because the ids belong to one Devin organization.

## Prompts

| Prompt | Used by | What it tells Devin |
| --- | --- | --- |
| [`reproduce.md`](prompts/reproduce.md) | The backlog check | Use the bug-check skill. Find out whether this bug still happens, and don't fix it. |
| [`deployed.md`](prompts/deployed.md) | The fix | Use the fix skill, starting from the backlog check's failing test when there is one |
| [`baseline.md`](prompts/baseline.md) | Plain Devin, for comparison | The ticket, "open a pull request", and "follow the repository's contributing guidelines" |

Words like `$ticket_key` are filled in for each ticket by [`run_tickets.py`](../pilot/run_tickets.py).

## Report formats

Devin ends every backlog check and every fix with a structured report in a fixed format. Each format is a
JSON Schema, which Devin's API accepts directly, and every report is checked against it on arrival. A
report in the right format can still be wrong, so the review packet then checks its claims against its
evidence, and the person who signs reruns that evidence.

- [`reproduction_result.schema.json`](schemas/reproduction_result.schema.json), for the backlog check:
  the verdict and Devin's confidence, the evidence (the test and how it ran), the commit that probably
  fixed the bug, the code involved, questions for the reporter, and how big a fix looks.
- [`ticket_result.schema.json`](schemas/ticket_result.schema.json), for a fix: the outcome and Devin's
  confidence, the root cause, the branch and its commits, how the bug was reproduced, the tests added and
  run, the pre-review check's result, and the risks and questions for a person.

Both end with `friction`: what slowed Devin down, in its own words. That's how problems with the machine
or the setup surface without anyone watching a session.

## The machine

[`machine-setup.md`](machine-setup.md) sets up the computer every Devin session starts from: access to the
fork only, Java 25, Docker, a warm build cache, this kit, and the Knowledge upload.
[`verify_machine.sh`](machine/verify_machine.sh) then checks the machine: the Fineract checkout and its
remotes, signing turned off (the person submitting signs), Java 25, Docker, enough memory, that Fineract
compiles, and that the kit and both skills are in place. The snapshot is saved only when every check
passes.
