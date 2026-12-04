# 3. The design

[What we found](2-what-we-found.md) leads to one goal: **more accepted fixes for less of the maintainers'
attention.** Six principles follow from it. Each one is carried by a Devin feature that this repository
configures.

## Six principles

### 1. Prove a bug exists before anyone pays to fix it

Bug trackers fill up with reports that are already fixed, too vague to act on, or about behaviour that's
intended. So the first thing Devin does is a cheap **backlog check**. For each open bug, it writes the
smallest test that would fail if the bug is real, runs it on today's code, and reports one of five
verdicts:

| Verdict | Evidence Devin leaves | What happens next |
| --- | --- | --- |
| Still happens | A failing test, pushed to a branch | Fix it, starting from that test |
| No longer happens | The test, now passing, and the commit that probably fixed it | Ask the reporter to confirm, then close the ticket |
| Needs a running server | Why a unit test can't show it | A person checks it with the full test setup |
| Needs more information | The questions to ask the reporter | Ask them |
| Works as designed | The code or document that says so (rarely used) | A maintainer decides |

Devin never fixes anything in this step, so a check costs a fraction of a fix and its answer is useful
either way. Bugs that still happen move to the fix step with their failing test already written.

**Carried by:** the skill [`fineract-bug-reproduction`](../.agents/skills/fineract-bug-reproduction/SKILL.md), a
results format ([`reproduction_result.schema.json`](../devin/schemas/reproduction_result.schema.json)), and a
spending cap of 3 ACUs per bug ([`config.example.toml`](../config.example.toml)). The report it produces:
[an example](../examples/backlog-check/backlog-report.md).

### 2. Fix only what a test can show

Every fix starts from a test that fails because of the bug, either the backlog check's or a new one, and
ends with that test passing. Devin makes the smallest change that fixes the cause. When the ticket leaves a
business rule unclear, such as how interest should round, Devin stops and asks rather than guesses.

**Carried by:** the skill [`fineract-ticket-to-pr`](../.agents/skills/fineract-ticket-to-pr/SKILL.md), alongside
Fineract's own `fineract-testing` and `fineract-database` skills, which Devin also loads.

### 3. Hold Devin to the customer's rules, no stricter and no looser

The [pre-review check](../checks/pre_review_check.py) turns Fineract's written rules into checks Devin runs
before handing anything over. Every rule names the file it comes from. It was tested against the
maintainers' own decisions: it blocks none of their 40 most recently accepted changes
([calibration](../discovery/output/check_calibration.md)), so it raises no false alarms on work they
approved. It has two modes. Devin runs the first. The
person submitting runs the second after signing, and it adds the signature and ticket-status checks.

**Carried by:** the check, called from the fix skill, and the Knowledge entry
[`build-environment`](../devin/knowledge/build-environment.md) for the build facts the docs leave out.

### 4. Devin prepares; a person submits

Fineract requires signed commits and makes the person submitting a change accountable for it. So Devin
never signs, never proposes a change to apache/fineract, and never comments on the bug tracker. It stops at
a branch on my copy of the code and a **review packet**. The packet:

- puts each claim Devin makes next to its evidence ("reproduced: here is the failing line"; "tests pass:
  here are the commands");
- **raises a red flag wherever the two disagree**, for example high confidence with no failing test, a test
  that failed, or a commit whose first line doesn't match the title;
- lists the steps to verify the fix by hand: take the fix out and watch the test fail, put it back and
  watch it pass;
- drafts the pull request description in Fineract's own template, with every checklist box left for the
  person to tick.

The person then runs [`prepare_submission.sh`](../checks/prepare_submission.sh), which makes them the author
of each commit, signs it, and runs the stricter checks. It pushes nothing: submitting stays their decision.

**Carried by:** the Knowledge entry [`submission-guardrails`](../devin/knowledge/submission-guardrails.md),
which holds even in a session started without the skill (from Slack, say), the result format
[`ticket_result.schema.json`](../devin/schemas/ticket_result.schema.json), and
[`review_packet.py`](../pilot/review_packet.py). Examples: [a clean packet](../examples/fix-run/packets/FINERACT-9901.md)
and [one with six red flags](../examples/fix-run/packets/FINERACT-9904.md).

### 5. Every review makes the next fix better

When maintainers comment on a submitted change, [`learn_from_reviews.py`](../pilot/learn_from_reviews.py)
reads what they said and sorts it into two kinds of lessons:

- **Rules Devin had and still missed.** These are written down in Fineract's guide, so the fix is to make
  them impossible to skip: a new rule in the pre-review check or a line in the skill's checklist.
- **New lessons.** Nothing Devin reads covers these. Each becomes a draft Knowledge entry.

A person edits each draft into one clear instruction, approves it, and
[`sync_primitives.py`](../pilot/sync_primitives.py) uploads it to Devin through its API. Nothing reaches
Devin without a person's approval, because a lesson learned from one comment can be wrong. Devin's own
reports of what slowed it down (the `friction` field in every result) feed fixes to its machine in the
same way.

**Carried by:** Knowledge, updated through the API. Example: [what maintainers taught us](../examples/fix-run/learning.md).

### 6. Count what the customer pays

The scorecard divides everything Devin spent by the fixes the maintainers accepted. That includes failed
sessions and the backlog check. Each session has a spending cap, each mode in a run has a budget, and every
run can first be rehearsed in a dry run that spends nothing. [Measuring success](5-measuring-success.md) has the details.

**Carried by:** ACU limits and the v3 sessions API, which reports what each session spent
([`devin_client.py`](../pilot/devin_client.py), [`run_tickets.py`](../pilot/run_tickets.py), [`score.py`](../pilot/score.py)).

## The Devin features used, and where

| Devin feature | What it is | How this deployment uses it | Where |
| --- | --- | --- | --- |
| **Skills** | Step-by-step procedures kept in a repository, which Devin finds on its machine | Two: check a bug, fix a bug. Devin also loads Fineract's own two. | [`.agents/skills/`](../.agents/skills) |
| **Knowledge** | Short notes Devin recalls when they're relevant | Only what Fineract's repository doesn't already say: submission guardrails, build facts, and reviewers' lessons once a person approves them | [`devin/knowledge/`](../devin/knowledge) |
| **Structured output** | A result in a fixed format, checked against a schema | One format for bug checks, one for fixes. Every result is checked against its format on arrival, then its claims against its evidence. | [`devin/schemas/`](../devin/schemas) |
| **Sessions API** | Starting and watching Devin sessions from code | Version 3 by default, because it reports what each session spent | [`pilot/devin_client.py`](../pilot/devin_client.py) |
| **ACU limits** | A cap on what one session may spend | 3 per bug check, 8 per fix, and a budget for each mode in a run | [`config.example.toml`](../config.example.toml) |
| **Machine snapshot** | The computer every session starts from | Java 25, Docker, a warm build cache, and a script that must pass before the snapshot is saved | [`devin/machine-setup.md`](../devin/machine-setup.md) |
| **Prompts and tags** | What each session is told, and labels to find it by | Three prompts (plain, bug check, fix). Each mode's prompt, skill and Knowledge are fingerprinted in the run log, and the runner refuses to continue a run if they change | [`devin/prompts/`](../devin/prompts) |

## What Devin is never allowed to do

| Never | Enforced by |
| --- | --- |
| Sign commits, propose changes upstream, or comment on the bug tracker | The skills, the guardrails Knowledge entry, and the setup: Devin is given access to my fork only |
| Change real code during a backlog check | The bug-check skill. A person sees exactly what's on each test branch. |
| Spend past its cap or its mode's budget | The cap is sent with every session, and the runner won't start a session that could take its mode past the budget |
| Work on anything that looks like a security problem | The ticket shortlist leaves those out, and `SECURITY.md` applies |

The judgment calls behind these choices, and the options I turned down, are in [Decisions](decisions.md).

**Next:** [4. A bug's journey](4-a-bugs-journey.md)
