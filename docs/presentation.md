# The presentation

The end-of-pilot review: the meeting a deployed engineer runs with the customer when a pilot ends. This
pilot is staged. I chose Fineract as my customer myself, and the live Devin sessions are still to run, so one
slide waits for them. Everything else is real: the data, the checks and the scripts. It's written as a
talk. Each slide gives what's on screen, what to say, and the file every number comes from, so
any number can be backed up if someone asks. About 15 minutes, then questions.

**The story in one sentence:** Fineract's limit is one person's attention, so this deployment makes Devin
spend as little of it as possible. Devin proves a bug before fixing it, checks its own claims, follows the
project's rules exactly, hands every change to a person, and learns from every review.

> **One slide waits for the live runs.** Slide 14 (results) is filled in from `runs/<id>/scorecard.md` and
> my review notes once the Devin sessions have run. Until then, show its table empty and say why: a
> rehearsal's numbers are made up, and an empty table can't be mistaken for a result.

| Part | Slides | Minutes |
| --- | --- | --- |
| The customer and what we found | 1 to 6 | 5 |
| The goal and the design | 7 to 12 | 5 |
| Demo | 13 | 1.5 |
| Results, feedback, next steps | 14 to 16 | 3.5 |

---

## 1. Devin at Apache Fineract: a pilot review

**On screen:** the title. Underneath: "Customer: the Apache Fineract project. Deployed engineer: me."
And the goal, large: **"More accepted fixes for less of the maintainers' attention."**

**Say:** "I didn't have a bank to deploy Devin at, so I found the closest public thing to a bank's
codebase and treated it as my customer. I measured how it works, found what was broken, built the
deployment, and set up the measurement that decides whether it worked."

## 2. Why this customer

**On screen:** three facts.

- **Core banking software:** loans, savings and accounting for banks, credit unions and microfinance
  institutions. A verified Digital Public Good.
- **A bank's rules:** every commit signed, every change tied to an open ticket, and a person accountable
  for anything an AI wrote.
- **Banks are already deploying Devin:** Goldman Sachs began a pilot in July 2025 and described a "hybrid
  workforce" in which people supervise the Devins.

**Say:** "That's the shape of a regulated deployment: Devin writes, and a person answers for it. Fineract
has that shape in public, with a history I can measure."

**Source:** [The customer](1-the-customer.md). Goldman Sachs:
[CNBC](https://www.nbcchicago.com/news/business/money-report/goldman-sachs-is-piloting-its-first-autonomous-coder-in-major-ai-milestone-for-wall-street/3787263/),
[Fortune](https://fortune.com/2025/07/14/goldman-sachs-ai-powered-software-engineer-devin-new-employee-increase-productivity-fears-of-job-replacement/).

## 3. The users are the reviewers

**On screen:** a table of the people, and what each needs.

| Who | What they need |
| --- | --- |
| **Maintainers**: 7 people accepted changes in 60 days | Fixes they wanted anyway, that cost less review time than they save |
| **Contributors**: 108 people wrote accepted changes | Not to be crowded out of the review queue |
| **Institutions** running Fineract, and the people who borrow and save with them | Correct money arithmetic, and reported bugs fixed |
| **Me**, the deployed engineer | Devin's work accepted without lowering the bar |

**Say:** "The users of this deployment aren't the people typing prompts. They're the maintainers who
review what Devin produces. If a change costs them more time than it saves, the deployment has failed,
however much code it wrote."

**Source:** [The customer](1-the-customer.md#who-the-people-are).

## 4. The work is waiting on people, not on code

**On screen:** two charts.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/who-merges-dark.svg">
  <img src="img/who-merges.svg" width="560" alt="Of 586 pull requests merged into Fineract's main branch from 5 October to 3 December 2026, one person merged 463 (79%). The other six merged 63, 31, 21, 4, 3 and 1.">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/wait-times-dark.svg">
  <img src="img/wait-times.svg" width="560" alt="Of 594 pull requests merged from 5 October to 3 December 2026, 50% waited more than a week from opening to merge.">
</picture>

**Say:** "In 60 days Fineract accepted 594 changes, almost ten a day. One committer accepted four out of
every five. Half of the accepted changes waited more than a week, 97 waited more than a month, and 63
were waiting on the day I measured. So a change that needs a second round of review costs days, not
minutes. The most useful thing Devin can do is hand over changes that pass the first time."

**Source:** [`discovery/output/baseline.md`](../discovery/output/baseline.md), measured by
[`baseline_metrics.py`](../discovery/baseline_metrics.py) and drawn by [`draw_charts.py`](../discovery/draw_charts.py).

## 5. AI help is normal here. Devin isn't part of it yet.

**On screen:** the chart, and one line under it: "Fineract also has a written AI policy, an `AGENTS.md`
file and two skills for AI agents."

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/ai-disclosure-dark.svg">
  <img src="img/ai-disclosure.svg" width="560" alt="AI tools named in Assisted-By lines in 249 of 793 commits (31%) from 5 October to 3 December 2026: Claude 228, OpenAI tools 12, Google tools 5, Grok 3, GitHub Copilot 2, other 1, Devin 0.">
</picture>

**Say:** "This customer isn't choosing between AI and no AI. A third of its commits already disclose AI
help, and every one of those commits has a person as its author: 47 different people, no bots. So Devin
competes with tools contributors already use. To earn a place, it has to be better at what reviewers
care about, and arrive in exactly the shape the project accepts."

**Source:** [What we found](2-what-we-found.md#ai-help-is-already-normal-here-on-the-projects-terms).

## 6. What stops an AI agent on day one

**On screen:** a checklist, each line with the file that enforces it.

- Unsigned commit: the automated checks fail (`verify-commits.yml`)
- Title without an open ticket: the automated checks fail (`pr-title-check.yml`)
- No `Assisted-By` line, no accountable person: against the AI policy (`CONTRIBUTING.md`)
- **No Docker: nothing compiles.** True since 11 November (FINERACT-2069), and `CONTRIBUTING.md` doesn't
  mention it: its prerequisites are Java 25 and Gradle
- The build asks for 12 GB of memory (`gradle.properties`)

**Say:** "Out of the box, an agent's pull request fails the automated checks before a person reads it.
The Docker requirement I found by building Fineract from scratch, the way Devin's machine would. It isn't
written anywhere, and the fix to the guide is a pull request I'll offer the project myself."

**Source:** [What we found](2-what-we-found.md#what-the-docs-dont-say).

## 7. The goal, and how it's counted

**On screen:**

> **Success** = more accepted fixes for less of the maintainers' attention
>
> **Attention per accepted fix** = the maintainers' comments on every pull request submitted, accepted or
> not ÷ fixes they accepted. My own review minutes are counted the same way.
>
> **Cost per accepted fix** = every ACU spent, failed sessions and backlog checks included ÷ fixes the
> maintainers accepted

Underneath: "A fair comparison: the same tickets, chosen before any session, the same starting code, and
machines that build Fineract the same way. Plain Devin gets the prompt a busy maintainer would actually
type."

**Say:** "Not pull requests opened. Those are cheap to make and expensive to review. Nobody can clock a
maintainer's minutes, so I count what they had to write: every comment on every pull request I submitted,
including the ones they turned down. And I count every ACU, including the ones that produced nothing,
because that's what a customer pays."

**Source:** [Measuring success](5-measuring-success.md), [`pilot/score.py`](../pilot/score.py).

## 8. The design: Devin prepares, a person submits

**On screen:** the eight steps, with Devin's steps highlighted.

```mermaid
flowchart LR
    A["1. Find<br/>(a person)"] --> B["2. Prove<br/>(Devin)"]
    B --> C["3. Fix<br/>(Devin)"]
    C --> D["4. Check<br/>(Devin)"]
    D --> E["5. Hand over<br/>(Devin to a person)"]
    E --> F["6. Sign and submit<br/>(a person)"]
    F --> G["7. Learn<br/>(a person)"]
    G --> H["8. Count<br/>(a script)"]
    G -. "lessons for the next fix" .-> C
    classDef devin fill:#257de0,stroke:#257de0,color:#ffffff
    class B,C,D,E devin
```

**Say:** "The customer's own rules decided the architecture. Signed commits and an accountable person mean
Devin never submits. Its job ends at a branch a careful reviewer can accept quickly, with the evidence laid
out. My job is to be the accountable person, which is the model Goldman describes."

**Source:** [A bug's journey](4-a-bugs-journey.md), [The design](3-the-design.md).

## 9. Prove a bug exists before paying to fix it

**On screen:** the summary of a backlog report, and its three example tickets.

| What Devin found | Evidence it leaves | What happens next |
| --- | --- | --- |
| Still happens | A failing test, on a branch | Fix it, starting from that test |
| No longer happens | The test, now passing, and the commit that probably fixed it | Ask the reporter, then close |
| Needs more information | The questions to ask | Ask the reporter |

**Say:** "Old backlogs are full of bugs that are already fixed or too vague to act on. So before any fix,
Devin runs a cheap check, with its own skill and a cap of 3 ACUs, and it fixes nothing. The answer is
useful either way: a failing test for a real bug, or the commit that fixed a stale one. Each comes with a
drafted comment for the bug tracker, which a person checks and posts. The maintainers get something even
if we never fix a thing."

**Source:** [the backlog-check skill](../.agents/skills/fineract-bug-reproduction/SKILL.md),
[`backlog_report.py`](../pilot/backlog_report.py), [an example report](../examples/backlog-check/backlog-report.md).

## 10. Devin's claims, checked against its own evidence

**On screen:** the top of a review packet for a made-up fix.

> **Devin's outcome:** ready for review, with high confidence
>
> **Red flags (6)**
> - No test failed before the fix, so nothing shows the bug existed and is now gone.
> - Devin says high confidence without a test that failed first.
> - No test was added. Fineract asks for one with every change.
> - Devin reports no test it ran and saw pass.
> - A test Devin ran failed.
> - A one-commit pull request needs the commit's first line to equal the title.

**Say:** "An agent's summary sounds just as confident whether or not the work is sound. So every claim
goes next to its evidence, and the packet raises a red flag wherever they disagree. Here Devin said 'high
confidence', but no test failed before the fix, none was added, and the one it ran failed. You see that
before you spend a minute on the code. Branches without red flags go to the front of the queue."

**Source:** [`review_packet.py`](../pilot/review_packet.py),
[this packet](../examples/fix-run/packets/FINERACT-9904.md), [a clean one](../examples/fix-run/packets/FINERACT-9901.md).

## 11. As strict as the customer, and no stricter

**On screen:** large: **"The pre-review check blocks 0 of the 40 changes the maintainers most recently
accepted."** Smaller: "One rule, as I first wrote it: 99 warnings on 11 of those 40. Narrowed to what
`AGENTS.md` actually says: 0."

**Say:** "Before holding Devin to a rule, I tested every rule against the maintainers' own decisions. A
rule that blocks code they accepted disagrees with them. A check stricter than the customer just creates
noise for the people it's meant to protect." If asked what it catches: "This test can't show that, since
all 40 were accepted. It shows the check raises no false alarms. Here's what a block looks like," and open
[the made-up example](../examples/pre-review-check/check-report.md): five blocks, each citing its source.

**Source:** [`pre_review_check.py`](../checks/pre_review_check.py), [`calibrate.py`](../checks/calibrate.py),
[`check_calibration.md`](../discovery/output/check_calibration.md).

## 12. Every review makes the next fix better

**On screen:** two columns from a learning report.

| Rules Devin had and still missed | New lessons |
| --- | --- |
| "Please also add a unit test for a loan with no interest, not just the daily case." | "Please take the BigDecimal scale from the loan's currency settings instead of hardcoding two decimal places." |
| Becomes a check or a checklist line, not more text | Becomes a draft Knowledge entry, uploaded only after a person approves it |

**Say:** "The clearest signal of what Devin got wrong arrives days after the session ends, in the
reviewers' comments. This loop brings it back. Nothing reaches Devin without a person's approval, because
a lesson learned from one comment can be wrong."

**Source:** [`learn_from_reviews.py`](../pilot/learn_from_reviews.py), [an example report](../examples/fix-run/learning.md).

## 13. Demo (90 seconds)

Everything here runs today against the simulated Devin, which spends nothing. In a terminal, from this
repository:

1. **The backlog check** (30 seconds):

   ```bash
   python3 pilot/run_tickets.py --arm reproduce --tickets tickets.example.csv --run-id demo
   ```

   ```bash
   python3 pilot/backlog_report.py runs/dry-run-demo --tickets tickets.example.csv
   ```

   Open `runs/dry-run-demo/backlog-report.md`: the verdicts, the evidence and the drafted tracker comments.

2. **The red flags** (30 seconds): open [the packet with six red flags](../examples/fix-run/packets/FINERACT-9904.md)
   and its [queue](../examples/fix-run/packets/README.md), where the clean branch comes first.

3. **What maintainers taught us** (30 seconds): open [the learning report](../examples/fix-run/learning.md)
   and [the draft lesson](../examples/fix-run/knowledge-drafts/review-lesson-money-and-rounding.md) it wrote.

After the live runs, end the demo on an accepted pull request on apache/fineract. If anything breaks
live, every file above is already in [`examples/`](../examples/README.md).

## 14. Results `[after the live runs]`

**On screen:** the scorecard: the same tickets, the same starting code, the two ways of working through
them.

| | Plain Devin | With this deployment |
| --- | --- | --- |
| Backlog checks run first | none | |
| Fix sessions | | |
| ACUs spent, all included | | |
| Devin said it was ready | | |
| Devin's claims and evidence agree | n/a | |
| Passed the pre-review check | | |
| Accepted upstream (merged) | | |
| **Maintainer comments per accepted fix** | | |
| **My review minutes per accepted fix** | | |
| **Dollars per accepted fix** | | |

Under it: stale tickets closed with evidence by the backlog check.

**Say:** first, what plain Devin was told: "the ticket, 'open a pull request', and 'follow the
repository's contributing guidelines', on a machine that can build." Then: "Failed sessions count in the
cost on both sides, and every backlog check is charged to the deployment's side." Say the sample size
out loud.

**Source:** `runs/<id>/scorecard.md`, written by [`score.py`](../pilot/score.py), and
[what each row means](5-measuring-success.md#the-scorecard). Until the live runs, show the table empty. A
rehearsal ([Run it yourself](7-run-it-yourself.md)) produces a scorecard in five minutes, but its numbers
are made up, so it stays off this slide.

## 15. Feedback for Cognition

**On screen:** six requests, the first two highlighted.

1. **A "hand over" ending**, alongside "open a pull request": the branch, the evidence and the pull
   request text, for a named person to sign and submit.
2. **A verify-only session** that may change test files only, and reports any attempt to change anything
   else.
3. The model and version in each session's record, for Fineract's `Assisted-By: TOOL-MODEL-VERSION` line.
4. Machine checks that must pass before a snapshot is saved, and run again when the customer's build changes.
5. ACUs in every API version, with totals by tag.
6. Review comments brought back as proposed Knowledge, with the approval step built in.

**Say:** "Two of these are products, not fixes. A verify-only session turns 'is this bug still real?'
into something any team with a backlog can buy. And a hand-over ending is what every regulated customer
needs: banks, every Apache project, anyone with a disclosure policy."

**Source:** [Feedback for Cognition](6-feedback-for-cognition.md).

## 16. What transfers, and the next 30 days

**On screen:**

**What transfers to the next customer:** the discovery scripts work on any GitHub repository. The
pre-review check is a list of the customer's own rules, each with its source, tested against their own
decisions. The backlog check, the review packet, the learning loop and the scorecard stay the same.

**The next 30 days:**

- Run the live pilot: the backlog check on [the shortlist](../discovery/output/jira_candidates.md) (74
  candidates out of 187 open bugs, drawn up on 4 December), then the two-way comparison.
- Offer the documentation fix for the Docker requirement upstream, as my own pull request.
- Post the backlog check's comments on stale tickets, after checking each one's evidence.
- Ask a maintainer to co-review the first batch, and grow only if their minutes per accepted fix fall.

**Say:** "For a paying customer I'd run the same discovery in the first week, and have the baseline before
the kickoff call."

---

## Questions to prepare for

**"Why are there no live results?"** My Devin quota ran out before the live runs. Everything that doesn't
need Devin is real: the measurements, the Docker finding, the bug shortlist, the check tested against 40
accepted changes, and every script, with 78 automated tests and full rehearsals. The runbook is ready ([Run it yourself](7-run-it-yourself.md)), and the
results slide is waiting for it.

**"Isn't the comparison rigged?"** Both sides get the same tickets, chosen before any session, and start
from the same commit, on machines that can build Fineract. Plain Devin gets the prompt a real maintainer would write. Failures count on both
sides, and the backlog check's whole cost is charged to the deployment.

**"Isn't the backlog check just a cheaper fix session?"** No. It never fixes anything, so its cap can stay
small and its instructions simple. Its answer is useful by itself: a stale ticket closed with evidence
saves the maintainers time even if no fix follows.

**"How do you know the red flags are right?"** They don't judge the code. They compare Devin's claims with
the evidence in its own report: a claimed reproduction without a failing test, a claimed pass without a
passing test. A person still reads every line.

**"What if a learned lesson is wrong?"** It never reaches Devin unless a person approves it. And a rule
Fineract already writes down, which Devin missed anyway, becomes a check rather than more text.

**"Why not let Devin open the pull requests?"** The customer's rules: signed commits and an accountable
person. Working around them would get the deployment thrown out.

**"The sample is tiny."** Yes. About ten tickets a side gives a direction, not proof. What scales is the
system and the measurement: the same scripts work for a hundred tickets.

**"What did Devin do badly?"** Answer from the `friction` field and the review notes once the live runs are
done, with two concrete examples. Until then, the rehearsal shows what the red flags are built to catch.

**"How does this transfer to an enterprise?"** Discovery from their repositories and tracker, rules from
their contributing guide and automated checks, a person in the loop wherever compliance needs one, and cost
per accepted fix as the measure.

**"Why Fineract?"** Real money arithmetic, strict contribution rules, public data to measure against, and
the same shape as a bank, which is who's buying Devin.

## Appendix slides

- **How the numbers were measured:** the queries, the period, how merges were counted
  ([What we found](2-what-we-found.md#how-these-numbers-were-measured)).
- **The pre-review check's rules**, each with its source in Fineract's files ([`pre_review_check.py`](../checks/pre_review_check.py)).
- **The judgment calls** and what I'd do differently ([Decisions](decisions.md)).
- **Every output, on made-up tickets** ([`examples/`](../examples/README.md)), in case the demo breaks.

Back to [the documents](README.md).
