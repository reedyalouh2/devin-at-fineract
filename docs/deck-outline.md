# Deck: Deploying Devin at Apache Fineract

A deployment review, the meeting a deployed engineer runs with a customer at the end of a pilot. About 15
minutes, then questions. Every number on a slide comes from a file in this repository; the file is named
under each slide so you can show it if asked.

Fill the `[after runs]` slots from `runs/<id>/scorecard.md` and your review notes. Until then, rehearse with
the dry-run scorecard and say clearly that it is a dry run.

---

## 1. Title

**Deploying Devin at Apache Fineract: a pilot review**

On screen: the title, "Customer: the Apache Fineract project. Deployed engineer: me.", and one line:
"Goal: pull requests the maintainers wanted, merged, at a cost they would pay."

Say: "I couldn't get a company to let me deploy Devin, so I found the closest public thing to a bank's
codebase and treated it as my customer."

## 2. Why this customer

**Fineract is core banking software with a bank's rules.**

On screen: three facts. Java 25 banking platform: loans, savings, accounting. Every commit must be signed;
a person is accountable for AI-written code. Banks are piloting Devin: Goldman Sachs announced a pilot in
July 2025 and described the Devins as supervised by humans.

Say: "That is exactly the shape of this deployment: Devin writes, a person is accountable."

Evidence: `docs/account-brief.md`.

## 3. Discovery: the bottleneck is reviewers, not code

On screen, large: **594 merged in 60 days. Median 7 days to merge. One committer merged 79%.**
Smaller: 71 waiting; a quarter take 18+ days; a tenth 53+ days.

Say: "So success can't be 'Devin opened pull requests'. Every pull request spends the scarcest thing this
customer has: one person's review time. I measure merged pull requests per minute of review."

Evidence: `discovery/output/baseline.md`, produced by `discovery/baseline_metrics.py`.

## 4. Discovery: they already use AI, just not Devin

On screen: **31% of commits disclose AI assistance. 92% of those name Claude. 0 name Devin.** Plus: the
project has an AI policy, an `AGENTS.md` and two agent skills.

Say: "This customer isn't choosing between AI and no AI. Devin is competing with how contributors already
work. It has to be better at what reviewers care about."

Evidence: `discovery/output/baseline.md`; `AGENTS.md` and `.agents/skills` in Fineract.

## 5. Discovery: what blocks an agent on day one

On screen, a checklist with the enforcing file next to each:
- Unsigned commit: CI fails (`verify-commits.yml`)
- Title without an Open or In Progress JIRA key: CI fails (`pr-title-check.yml`)
- No `Assisted-By` trailer, nobody accountable: against the AI policy
- **No Docker: nothing compiles**, since FINERACT-2069 three weeks ago, while `CONTRIBUTING.md` says Docker
  isn't required
- Gradle wants a 12 GB heap

Say: "Out of the box, Devin's pull requests fail CI before a human reads them. And the Docker one I found by
building it myself; it isn't written anywhere."

Evidence: `docs/account-brief.md` > What the docs don't say.

## 6. The design: Devin never submits

On screen: the flowchart from the README. Ticket shortlist, Devin session, branch on my fork, pre-review
check, my review, I become the author and sign, pull request upstream, CI, maintainer, scorecard.

Say: "The signing rule and the AI policy decided the architecture. Devin's job ends at a branch a careful
reviewer can accept quickly. Mine is to be the accountable human, the same model Goldman described."

Evidence: `docs/submission-workflow.md`, `gate/prepare_submission.sh`.

## 7. Making Devin succeed: one primitive per failure mode

On screen, a table:

| Failure mode it prevents | Primitive | File |
| --- | --- | --- |
| Fixes without proof | Skill: reproduce with a failing test first | `.agents/skills/fineract-ticket-to-pr/SKILL.md` |
| CI and style failures | Pre-review check, run by Devin before handoff | `gate/pre_review_check.py` |
| Rules the repo doesn't state | Knowledge, only what the repo doesn't already say | `devin/knowledge/` |
| Can't tell what happened at scale | Structured output, validated | `devin/schemas/ticket_result.schema.json` |
| Runaway cost | ACU cap per session, budget per run | `config.example.toml` |
| Build fails in the VM | Machine setup and a check script | `devin/machine-setup.md` |

Say: "Two choices I'd defend. Playbooks became Skills in October, so the procedure is a skill in a repo, and
Devin also loads the customer's own two skills. And Knowledge holds only what the repository doesn't say,
because duplicating the repo's docs creates two sources of truth that drift."

Then the calibration line: "Before holding Devin to the pre-review check, I ran it on the 40 most recent pull
requests the maintainers merged. It blocks none of them. My first version raised 99 warnings about the legacy
command API on accepted code, so I narrowed that rule to what `AGENTS.md` actually says. A check that's stricter
than the customer just creates noise."

Evidence: `discovery/output/gate_calibration.md`, produced by `gate/calibrate.py`.

## 8. Demo (90 seconds)

1. Run the pre-review check on a baseline branch: BLOCK for the missing trailer, the title, and the style
   violations, each with the customer's rule cited.
2. Run it on the deployed branch for the same ticket: READY FOR REVIEW.
3. Open the merged upstream pull request with the maintainer's approval.

Fallback if anything breaks live: screenshots in the appendix.

## 9. Results: baseline against deployed `[after runs]`

On screen: the scorecard. Same tickets, same machine, two arms.

| | Baseline | Deployed |
| --- | --- | --- |
| Produced a reviewable change | | |
| Passed the pre-review check | | |
| My review minutes, median | | |
| Merged upstream | | |
| ACUs per merged pull request | | |
| My minutes per merged pull request | | |

Say what the baseline was: "the ticket and 'open a pull request', what a busy maintainer would actually type,
on a machine that can build. Failed sessions count in the cost for both arms." State the sample size out loud.

Evidence: `runs/<id>/scorecard.md`.

## 10. What merged `[after runs]`

On screen: each upstream pull request, with link, CI result, review rounds, and days to merge against the
customer's 7-day median.

## 11. Economics `[after runs]`

On screen: dollars per merged pull request at your plan's ACU price, and minutes of your review per merged
pull request. Then the customer's side: reviewer rounds avoided.

Say: "I count every ACU, including sessions that produced nothing, because that's what a customer pays."

## 12. Feedback for Cognition `[after runs, from the friction field]`

On screen: three specific product requests, each with evidence. Candidates so far:
- **A signed-commit handoff.** Apache projects and regulated teams require commits signed by an accountable
  person. Devin could produce a "submission kit" (branch, PR text, re-sign command) as a first-class ending.
- **Cost per session in every API version.** Only v3 reports `acus_consumed`, so cost-per-outcome needs v3.
- **Machine checks as a primitive.** A failing build in the VM wastes a whole session; a check that must pass
  before a snapshot is saved would catch the Docker problem in setup.

Replace or confirm these with what the `friction` field and your sessions actually show.

## 13. What transfers to the next customer

On screen: the kit. Discovery scripts work on any GitHub repository and Jira project. The pre-review check is a
list of the customer's own rules with citations. The skill, Knowledge and scorecard structure stay the same.

Say: "For a paying customer I'd run the same discovery on day one and have the baseline before the kickoff call."

## 14. Next 30 days

- Send the documentation fix for the Docker requirement upstream (my own pull request).
- Propose an agent-neutral contribution skill to Fineract, so every agent submits correctly.
- Scheduled Devin sessions that triage new bug tickets nightly into the shortlist.
- Ask a maintainer to co-review the next batch, and grow only if their review time per merge falls.

---

## Questions to prepare for

**"Isn't the baseline a strawman?"** Same tickets, chosen before any run, the same machine that can build,
and a prompt a real maintainer would write. The difference measured is the deployment, not a broken setup.

**"N is tiny."** Yes. The result is directional. The asset is the system and the measurement, which scale to
any number of tickets.

**"Why not let Devin open the pull requests?"** The customer's rules: signed commits and an accountable human.
Working around them would get the deployment thrown out.

**"What did Devin do badly?"** Answer from the `friction` data and the review notes. Have two concrete examples.

**"How does this transfer to an enterprise?"** Discovery from their GitHub and Jira, rules from their
CONTRIBUTING and CI, a human in the loop where compliance needs one, cost per merged pull request as the metric.

**"Why Fineract?"** Real money logic, strict contribution rules, public data to measure against, and the same
shape as a bank: which is who's buying Devin.

## Appendix slides

- Methodology: queries, time window, how merges were counted (`discovery/baseline_metrics.py`).
- The pre-review check's rules with their sources (`gate/pre_review_check.py`).
- Decisions and what I'd do differently (`docs/decisions.md`).
- Demo screenshots.
