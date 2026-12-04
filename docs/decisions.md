# Decisions

The judgment calls in this deployment, what I considered, and why I chose what I did. These are the
questions an interviewer will push on, so each answer has to be mine.

## Devin never submits; I re-author and sign

**Chosen:** Devin pushes a branch to my fork. I review it, become the author, sign it and open the pull request.
**Considered:** letting Devin open pull requests from my fork with `Co-authored-by`; giving Devin a signing key.
**Why:** Fineract's CI fails unsigned commits, and its AI policy makes the human submitter accountable. The
project's AI-assisted commits are already authored by people with an `Assisted-By` trailer, so this matches the
customer's norm. A signing key on Devin's machine would put my identity on code I hadn't read.

## The baseline gets a machine that can build

**Chosen:** the baseline arm runs after machine setup steps 1 to 3 (Java 25, Docker, warm Gradle cache), with no
Knowledge, no deployment skill and a plain prompt.
**Considered:** a baseline that follows `CONTRIBUTING.md` literally, without Docker.
**Why:** that baseline would fail on the build, and the comparison would measure a setup bug any engineer fixes in
minutes. I want the comparison to isolate what the deployment adds. The Docker finding is presented separately, as
discovery.

## The baseline prompt is what a busy maintainer would type

**Chosen:** the ticket, "open a pull request", "follow the repository's contributing guidelines".
**Why:** anything less is a strawman, and anything more is the deployment. The prompt is in
`devin/prompts/baseline.md`, and its hash is logged with every session, so the arms can't drift mid-run.

## Knowledge holds only what the repository doesn't say

**Chosen:** three entries: submission guardrails, build facts the docs miss, and reviewers' unwritten rules.
**Considered:** copying `CONTRIBUTING.md` and `AGENTS.md` into Knowledge.
**Why:** Devin reads the repository, and the customer maintains those files. A copy is a second source of truth
that goes stale. The guardrails are the exception: they must hold even in a session started from Slack without
the skill.

## A skill, not a Playbook

**Chosen:** the procedure lives in `.agents/skills/fineract-ticket-to-pr/SKILL.md` in this repository, which Devin
loads when the repository is on its machine.
**Why:** Cognition is moving Playbooks to Skills; accounts created after October 24, 2026 have no Playbooks. Skills
follow the open Agent Skills standard, the same format Fineract's own two skills use. Accounts that still have
Playbooks can paste the same text into one (`playbook_id` in the config).

## Review lessons are curated by a person

**Chosen:** `mine_reviews.py` counts themes and quotes examples; I write the lessons.
**Why:** a lesson inferred from keyword matches would teach Devin noise with confidence. A theme qualifies only if
two reviewers or three pull requests raised it and no project document already covers it.

## Cost counts failures

**Chosen:** ACUs per merged pull request divides every ACU an arm spent, failed sessions included, by merges.
**Why:** that is what a customer pays. Dividing by successful sessions only would flatter both arms.

## The v3 API for sessions

**Chosen:** v3 by default, v1 supported.
**Why:** only v3 reports `acus_consumed` per session, and cost per outcome is the number the customer cares about.
With v1, the scorecard leaves cost out rather than guessing.

## At most three open pull requests

**Chosen:** a hard cap, and an introduction on the dev list before the first pull request.
**Why:** one committer merges 79% of pull requests. Flooding their queue would cost the customer exactly what the
deployment is supposed to save, and would end the deployment.

## What I'd revisit

- Whether one shared run budget across both arms biases toward whichever arm runs first. With equal tickets it
  shouldn't, but check the scorecard's session counts match.
- Whether a stricter ticket shortlist (only tickets with a stack trace) changes the result more than the deployment does.
