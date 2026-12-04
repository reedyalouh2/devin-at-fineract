# Decisions

The judgment calls in this deployment: what I chose, what else I considered, and why. These are the
questions an interviewer or a customer will push on, so each answer has to hold up.

## Devin never submits; a person re-authors and signs

**Chosen:** Devin pushes a branch to my fork. I review it, become the author, sign it and open the pull request.
**Considered:** letting Devin open pull requests from my fork with a `Co-authored-by` line; giving Devin a
signing key.
**Why:** Fineract's automated checks fail unsigned commits, and its AI policy makes the person who submits
accountable. The project's AI-assisted commits are already authored by people with an `Assisted-By` line,
so this matches the customer's own norm. A signing key on Devin's machine would put my identity on code I
hadn't read.

## Prove a bug exists before paying to fix it

**Chosen:** a separate backlog check, with its own skill, results format and a 3-ACU cap, that never fixes
anything. Only bugs it confirms go on to a fix.
**Considered:** letting the fix session reproduce first and stop if it can't, which the fix skill also does.
**Why:** an old backlog holds bugs that are already fixed, vague, or not bugs at all. A fix session may
spend up to 8 ACUs and a check up to 3, and on a stale ticket a fix session buys nothing. The check also produces
something maintainers value on its own: tickets closed with evidence. Keeping it a separate mode lets the
cap stay small and the instructions stay simple. "Don't fix it" is easier to follow than "fix it, unless...".

## Check Devin's claims against its own evidence

**Chosen:** a review packet that puts each claim next to its evidence and raises red flags where they
disagree, before anyone reads the code.
**Considered:** handing over Devin's summary as written.
**Why:** an agent's summary is fluent whether or not the work is sound. The structured result makes each
claim checkable: did a test fail before the fix, did the tests it ran pass, did the pre-review check run.
A person reviewing ten branches should spend their minutes on the ones that deserve them.

## The plain-Devin comparison gets a machine that can build

**Chosen:** plain Devin runs after machine setup steps 1 to 3 (Java 25, Docker, warm build cache), with no
Knowledge, no deployment skill and a plain prompt.
**Considered:** following `CONTRIBUTING.md` to the letter, without Docker.
**Why:** that version would fail on the build, and the comparison would measure a setup bug any engineer
fixes in minutes. The comparison should isolate what the deployment adds. The Docker finding is presented
separately, as discovery.

## Both sides start from the same tickets

**Chosen:** plain Devin tries to fix every ticket on the list. The deployment checks every ticket and fixes
only the bugs that still happen, and the scorecard charges the check's full cost to the deployment.
**Considered:** running both sides only on the bugs the backlog check confirmed.
**Why:** that would hand plain Devin the check's filtering for free and hide the check's cost. Starting
from the same list compares the two ways of working through it, and that's the decision a customer faces.

## Plain Devin's prompt is what a busy maintainer would type

**Chosen:** the ticket, "open a pull request", "follow the repository's contributing guidelines".
**Why:** anything less is a strawman, and anything more is the deployment. The prompt is in
[`devin/prompts/baseline.md`](../devin/prompts/baseline.md). Its fingerprint is logged with every session
and checked before each new one, so neither side can drift mid-run.

## Knowledge holds only what the repository doesn't say

**Chosen:** three entries: submission guardrails, build facts the docs miss, and reviewers' unwritten rules.
**Considered:** copying `CONTRIBUTING.md` and `AGENTS.md` into Knowledge.
**Why:** Devin reads the repository, and the customer maintains those files. A copy is a second source of
truth that goes stale. The guardrails are the exception: they must hold even in a session started from
Slack, without the skill.

## Skills, not Playbooks

**Chosen:** the procedures live in `.agents/skills/` in this repository, which Devin loads when the
repository is on its machine.
**Why:** Cognition is moving Playbooks to Skills, and accounts created after 24 October 2026 have no
Playbooks. Skills follow the open Agent Skills format, the same one Fineract's own two skills use. Accounts
that still have Playbooks can paste the same text into one (`playbook_id` in the config).

## Lessons reach Devin only through a person

**Chosen:** [`mine_reviews.py`](../discovery/mine_reviews.py) and [`learn_from_reviews.py`](../pilot/learn_from_reviews.py)
count, quote and draft. A person writes the lesson and approves it before it's uploaded.
**Why:** a lesson inferred from keyword matches would teach Devin noise with confidence. For past reviews,
a theme qualifies only if two reviewers or three pull requests raised it and no project document already
covers it. For reviews of our own changes, a missed written rule becomes a check, not more text.

## The `Assisted-By` value is configurable

**Chosen:** `Assisted-By: Devin` by default, and a setting for the exact value.
**Why:** Fineract's policy asks for `TOOL-MODEL-VERSION`, and contributors using other tools write exact
model names. The setting lets the submitter write the most exact value they can confirm, and the gap is
in the [feedback for Cognition](6-feedback-for-cognition.md#3-the-model-and-version-in-each-sessions-record).

## Cost counts failures, and the backlog check

**Chosen:** ACUs per accepted fix divides every ACU a side spent by the fixes accepted. That includes
failed sessions and, for the deployment, every backlog check, even on bugs that were already fixed.
**Why:** that's what a customer pays. Dividing by successful sessions only would flatter both sides.
Charging all of the check to fixes overstates their cost a little, and I'd rather overstate than flatter.

## The v3 API for sessions

**Chosen:** v3 by default, v1 supported.
**Why:** only v3 reports the ACUs each session used, and cost per outcome is the number the customer cares
about. With v1, the scorecard leaves cost out rather than guess.

## At most three open pull requests

**Chosen:** a limit of three, which I keep by hand (no script enforces it), and an introduction on the
mailing list before the first ticket comment or pull request.
**Why:** one committer accepts 79% of changes. Flooding their queue would cost the customer exactly what the
deployment is supposed to save, and it would end the deployment.

## Names are withheld

**Chosen:** "Committer A" to "Committer G", ranked by merges, in the charts and in the data behind them.
Authors are counted, never listed.
**Why:** the data is public, but the point is the pattern, not the person.

## What I'd revisit

- Whether a stricter shortlist, for example only tickets with a stack trace, changes the result more than
  the deployment does.
- Whether the backlog check's 3-ACU cap is right. The first live run's spend per verdict will say.
- Whether review packets shorten review time as much as I expect. My review minutes per branch, recorded
  in `reviews.csv`, will say.

**Next:** [The presentation](presentation.md), or back to [the documents](README.md).
