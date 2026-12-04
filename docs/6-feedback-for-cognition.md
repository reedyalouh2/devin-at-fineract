# 6. Feedback for Cognition

A deployed engineer also carries what the field teaches back to the product. These six requests come from
building and rehearsing this deployment. Each says what happened, the evidence, what I built to work around
it, and what I'm asking for.

They were observed before any live session. Live sessions will confirm, sharpen or replace them, using the
`friction` field that every session reports and [`learn_from_reviews.py`](../pilot/learn_from_reviews.py)
collects.

## 1. A "hand over" ending, alongside "open a pull request"

**What happened.** Fineract's automated checks reject unsigned commits, and its AI policy makes the person
who submits a change accountable for it. All 249 AI-assisted commits in the period were authored by people,
47 different ones. A pull request opened straight from a session has no accountable person, and its commits
must still pass the signature check.

**What I built.** Devin stops at a branch. [`review_packet.py`](../pilot/review_packet.py) turns its
structured result into a packet: each claim next to its evidence, red flags where they disagree, steps to
verify by hand, and the pull request text in the project's template.
[`prepare_submission.sh`](../checks/prepare_submission.sh) then makes the person the signed author.

**The ask.** A built-in session ending that produces that bundle and leaves signing and submitting to a
named person.

**Who else needs it.** Every regulated customer. Goldman Sachs describes its Devins as supervised by people
([CNBC](https://www.nbcchicago.com/news/business/money-report/goldman-sachs-is-piloting-its-first-autonomous-coder-in-major-ai-milestone-for-wall-street/3787263/)).

## 2. A verify-only session

**What happened.** The backlog check is only worth trusting if Devin fixes nothing while checking. Today the
only guard is an instruction in a skill.

**What I built.** A separate skill, a separate results format and a 3-ACU cap
([design](3-the-design.md#1-prove-a-bug-exists-before-anyone-pays-to-fix-it)).

**The ask.** A session setting that limits what Devin may change, for example test files only, and reports
any attempt to change anything else. With it, "is this bug still real?" becomes a product of its own:
evidence-based triage for any team's backlog.

## 3. The model and version in each session's record

**What happened.** Fineract asks for `Assisted-By: TOOL-MODEL-VERSION`, and contributors using other tools
write exact names: `claude-opus-5-5` appears in 158 commits. I couldn't find a model or version among the
session API's documented fields. So the kit writes `Assisted-By: Devin` unless the submitter sets something
more exact in [the config](../config.example.toml). Devin's SDK reports the model for local sessions;
whether cloud sessions expose it too is the first thing to check in a live session.

**The ask.** The model and version behind each session in the API response, or an `Assisted-By` value ready
to paste.

**Who else needs it.** Every Apache project, under the foundation's
[generative tooling guidance](https://www.apache.org/legal/generative-tooling.html), and any company with a
disclosure policy.

## 4. Machine checks that run before a snapshot is saved, and again when the customer's build changes

**What happened.** Fineract started needing Docker to compile on 11 November 2026, and its contributor guide
doesn't mention it yet ([what we found](2-what-we-found.md#what-the-docs-dont-say)). A Devin machine set up by
the guide would spend every session's ACUs failing to build.

**What I built.** A check script, [`verify_machine.sh`](../devin/machine/verify_machine.sh), run by hand
before saving the snapshot.

**The ask.** Let a customer attach a check like this to the machine setup, so a snapshot can't be saved
until it passes, and run it again on a schedule. A change in the customer's build would then show up as one
failed check instead of many failed sessions.

## 5. What each session cost, in every API version

**What happened.** Cost per accepted fix is the number a customer's budget owner asks for. Version 3 of the
sessions API reports the ACUs each session used; version 1 doesn't, so a v1 scorecard has to leave cost out.

**What I built.** Support for both, with v3 as the default. The scorecard says when cost is unknown instead
of guessing.

**The ask.** ACUs in every session response, and totals by tag, so cost per outcome is a query rather than
a script.

## 6. Learning from reviews that arrive after the session ends

**What happened.** The clearest signal of what Devin got wrong arrives days after the session ends, in
maintainers' comments on the pull request.

**What I built.** [`learn_from_reviews.py`](../pilot/learn_from_reviews.py) sorts those comments into rules
Devin had and missed, and new lessons. It drafts a Knowledge entry for each new lesson and waits for a
person to approve it before anything is uploaded.

**The ask.** A supported way to bring review comments back as proposed Knowledge, with the approval step
built in.

**Next:** [7. Run it yourself](7-run-it-yourself.md)
