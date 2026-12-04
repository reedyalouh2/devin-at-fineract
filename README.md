# Devin at Apache Fineract

**How to deploy an AI software engineer at the open-source software that runs loans and savings for banks
and microfinance institutions, held to every rule the project already has. Designed, built, tested and
rehearsed.**

[Devin](https://devin.ai) is Cognition's AI software engineer. [Apache Fineract](https://github.com/apache/fineract)
is an open-source core banking platform. In its own words: "By making robust banking technology openly
available, it lowers barriers for institutions and innovators to reach underserved and unbanked populations."

I didn't have a bank to deploy Devin at, so I found the closest public thing to a bank's codebase and treated
it as my customer, the way a deployed engineer at Cognition would treat a bank. Written so anyone can follow
it, technical or not, this repository shows what I did:

1. **Listened to the data.** I measured how Fineract's people work today and found where work gets stuck.
2. **Found what nobody had written down.** Since November, Fineract can't be compiled without Docker (a
   tool that runs software in containers), because one build step now starts a database in one. The
   contributor guide doesn't mention it, so anyone who sets up by the guide, person or AI, fails on their
   first build.
3. **Built what Devin needs to help without adding to anyone's workload.** That means checking old bug
   reports, proving each bug before fixing it, handing every change to a person with the evidence laid
   out, and learning from what reviewers say.
4. **Set up the measurement that decides whether it worked.** Devin works through the same bugs twice: as
   plain Devin, the way a new customer would use it, and with this deployment. For each, it counts the
   fixes the maintainers accepted, how many comments each accepted fix cost them, and the cost per accepted
   fix with every failed attempt included.

[The people](#start-with-the-people) · [The problem](#the-problem-in-three-charts) ·
[What Devin does here](#what-this-deployment-makes-devin-do) · [One bug's journey](#one-bugs-journey) ·
[What's real](#whats-real-and-whats-waiting) · [Read more](#read-more) · [Glossary](#words-used-here)

> **Where it stands, 4 December 2026: built and rehearsed, not yet run.** The research, the charts, the
> bug shortlist, the safety checks and all the tooling are real, and 78 automated tests cover the code. The
> Devin sessions themselves are still waiting, because my Devin quota ran out before the live runs. Until
> they run, every Devin output in this repository is a clearly labelled rehearsal or illustration.
> [What's real and what's waiting](#whats-real-and-whats-waiting) has the details.

## Start with the people

Everything here is judged by what it does for these people:

| Who | How many (5 Oct to 3 Dec 2026) | What they need from Devin |
| --- | --- | --- |
| **Maintainers**: the people who accept changes ("merge" them) | 7 people merged anything; one of them merged 79% | Fixes they would have wanted anyway, that cost less of their time to review than they save |
| **Contributors**: the people who propose changes | 108 people wrote accepted changes | Not to be crowded out of the review queue |
| **Institutions running Fineract**, and the people who borrow and save with them | Fineract is a verified [Digital Public Good](https://www.digitalpublicgoods.net/r/apache-fineract) | Correct money arithmetic, and reported bugs actually fixed |
| **Me**, the deployed engineer | 1 | Devin's work accepted without lowering the bar. I answer for every line Devin writes. |

## The problem, in three charts

All three come from Fineract's public history, measured by [`discovery/baseline_metrics.py`](discovery/baseline_metrics.py)
and drawn by [`discovery/draw_charts.py`](discovery/draw_charts.py). The full numbers are in
[`discovery/output/baseline.md`](discovery/output/baseline.md).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/who-merges-dark.svg">
  <img src="docs/img/who-merges.svg" width="720" alt="Bar chart. Of 586 pull requests merged into Fineract's main branch from 5 October to 3 December 2026, one person merged 463 (79%). The other six merged 63, 31, 21, 4, 3 and 1.">
</picture>

**What it means:** almost every change passes through one person's hands. Anything that adds to their
review load slows the whole project down, even if it adds code.

_Why 586 here and 594 below: this chart reads who merged each change from the project's history, where 586
of the 594 pull requests GitHub marks as merged appear as merge commits on the main branch._

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/wait-times-dark.svg">
  <img src="docs/img/wait-times.svg" width="720" alt="Column chart of how long the 594 pull requests merged from 5 October to 3 December 2026 waited from opening to merge: under a day 16%, 1 to 3 days 19%, 3 to 7 days 15%, 1 to 2 weeks 17%, 2 to 4 weeks 17%, 1 to 2 months 8%, over 2 months 8%. Half waited more than a week.">
</picture>

**What it means:** half of the changes Fineract accepted waited more than a week, and 97 waited more than
a month. The queue is made of people's attention, not of code.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/ai-disclosure-dark.svg">
  <img src="docs/img/ai-disclosure.svg" width="720" alt="Bar chart of AI tools named in Assisted-By lines in 249 of 793 commits (31%) from 5 October to 3 December 2026: Claude 228, OpenAI tools 12, Google tools 5, Grok 3, GitHub Copilot 2, other 1, Devin 0.">
</picture>

**What it means:** Fineract already accepts AI-assisted work, about a third of all commits, on one
condition: a person answers for it and says which tool helped. Devin isn't in that picture yet. To earn
a place, it has to be better than those tools at what reviewers care about.

**So the goal isn't more code. It's more accepted fixes for less of the maintainers' attention.** Every
part of this deployment is built around that. Nobody can clock a maintainer's minutes, so the pilot counts
what they had to write: their comments on every pull request submitted, per accepted fix. Beside it go my
own review minutes and the cost in ACUs, per accepted fix, for plain Devin and for this deployment alike.

## What this deployment makes Devin do

| | What Devin does | Why the maintainers care |
| --- | --- | --- |
| **1. Checks the backlog** | Before anyone spends money on a fix, Devin tests whether each reported bug still happens on today's code. It leaves proof either way: a test that fails because of the bug, or the commit that already fixed it. It never fixes anything in this step. | Stale bug reports get closed with evidence. Real ones arrive with a test attached. |
| **2. Proves, then fixes** | Every fix starts from a test that fails because of the bug and ends with that test passing. | A reviewer can see that the bug existed and is gone. |
| **3. Follows the house rules** | Before handing anything over, Devin runs a check built from Fineract's own written rules, each one cited ([see it catch a made-up change](examples/pre-review-check/check-report.md)). It's exactly as strict as the maintainers: tested on the last 40 changes they accepted, it blocks none of them. | Nothing fails on style, titles or signatures before a person reads it, and no rule is stricter than theirs. |
| **4. Hands over and never submits** | Devin stops at a branch and a review packet. The packet puts each claim Devin makes next to its evidence and raises a red flag wherever the two disagree. A person signs and submits. | Fineract's AI policy holds a person accountable, and this keeps that true. |
| **5. Learns from every review** | What maintainers say about submitted changes becomes proposed lessons for Devin. A person approves each one before Devin sees it. | Reviewers stop having to say the same thing twice. |
| **6. Counts the real cost** | Cost per accepted fix, in ACUs and in the maintainers' comments, with every failed session included, compared with plain Devin on the same bugs. | That's what a customer actually pays, in money and in attention. |

## One bug's journey

> The links in the last column open [examples](examples/README.md): made-up tickets run through the real
> scripts, so you can see exactly what each step hands to the next. Nothing in them happened. The ticket
> list in step 1 is real.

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

| Step | What happens | Done by | What it produces |
| --- | --- | --- | --- |
| **1. Find** | Shortlist open bugs that are clear, unclaimed and have no fix in progress. | [`discovery/jira_candidates.py`](discovery/jira_candidates.py), then a person chooses | [The real shortlist](discovery/output/jira_candidates.md): 74 candidates out of 187 open bugs |
| **2. Prove** | Devin checks whether each bug still happens, and fixes nothing. | [the backlog-check skill](.agents/skills/fineract-bug-reproduction/SKILL.md), [`pilot/backlog_report.py`](pilot/backlog_report.py) | [A backlog report](examples/backlog-check/backlog-report.md), with draft comments for the bug tracker |
| **3. Fix** | Starting from the failing test, Devin makes the smallest fix. | [the fix skill](.agents/skills/fineract-ticket-to-pr/SKILL.md) | A branch on my copy of the code |
| **4. Check** | Devin runs the pre-review check and fixes whatever it blocks. | [`checks/pre_review_check.py`](checks/pre_review_check.py) | A branch that passes Fineract's written rules |
| **5. Hand over** | Each claim Devin makes goes next to its evidence, with the steps to verify it. | [`pilot/review_packet.py`](pilot/review_packet.py) | [A review packet](examples/fix-run/packets/FINERACT-9901.md) and [a draft pull request](examples/fix-run/packets/FINERACT-9901.pr.md) |
| **6. Sign and submit** | A person reads every line, becomes its author, signs it and submits it. | [`checks/prepare_submission.sh`](checks/prepare_submission.sh) | A pull request on apache/fineract |
| **7. Learn** | Maintainers' comments become proposed lessons for Devin. | [`pilot/learn_from_reviews.py`](pilot/learn_from_reviews.py) | [What maintainers taught us](examples/fix-run/learning.md) and [draft lessons](examples/fix-run/knowledge-drafts/review-lesson-money-and-rounding.md) |
| **8. Count** | Cost and maintainer attention per accepted fix, failures included, for plain Devin and for this deployment. | [`pilot/score.py`](pilot/score.py) | [The scorecard](docs/5-measuring-success.md#the-scorecard) |

[A bug's journey](docs/4-a-bugs-journey.md) walks through it in detail.

## What's real and what's waiting

| Piece | State | Evidence |
| --- | --- | --- |
| How Fineract's review pipeline performs | **Done**, from public data | [`discovery/output/baseline.md`](discovery/output/baseline.md) |
| A build requirement missing from Fineract's docs | **Found** by building Fineract myself | [What we found](docs/2-what-we-found.md#what-the-docs-dont-say) |
| The pre-review check | **Done.** No false alarms: it blocks none of the last 40 accepted changes. What it catches is shown on [a made-up change](examples/pre-review-check/check-report.md); on real ones, the pilot will show. | [`discovery/output/check_calibration.md`](discovery/output/check_calibration.md) |
| The bug shortlist from Fineract's tracker | **Done**, 4 December: 74 candidates out of 187 open bugs, with claimed and security-related ones left out | [`discovery/output/jira_candidates.md`](discovery/output/jira_candidates.md) |
| Every script in the journey above | **Done**: 78 automated tests of the Python code, and full rehearsals against a simulated Devin. The two shell scripts have no automated tests. | [`tests/`](tests/), [`examples/`](examples/README.md) |
| Devin sessions: the backlog check, plain Devin, and Devin with this deployment | **Waiting** for Devin quota | [Run it yourself](docs/7-run-it-yourself.md) |
| Changes submitted to Fineract | **Waiting**. The project's mailing list hears about it first. | [The introduction](docs/guides/dev-list-intro.md) |
| Lessons mined from Fineract's past reviews | **Ready to run** on a machine with a free GitHub token. Reading about 400 reviews takes about 1,200 requests to GitHub, which allows 60 an hour without a token, and this build machine may not call GitHub's API for Fineract at all. | [`discovery/mine_reviews.py`](discovery/mine_reviews.py) |

## Read more

| If you have | Read |
| --- | --- |
| 5 minutes | This page, then [The customer](docs/1-the-customer.md) |
| 30 minutes | The seven short documents in [`docs/`](docs/README.md), in order |
| A presentation slot | [The presentation](docs/presentation.md): the talk, slide by slide |
| Questions about the choices | [Decisions](docs/decisions.md): each choice, what else was possible, and why |
| An engineer's afternoon | [Run it yourself](docs/7-run-it-yourself.md), then the code. It uses only Python's standard library. |

## What's in this repository

| Folder | In plain words |
| --- | --- |
| [`docs/`](docs/README.md) | The story: the customer, what we found, the design, a bug's journey, measuring success, feedback for Cognition, and how to run it |
| [`discovery/`](discovery/README.md) | Scripts that measured Fineract from public data, and what they found |
| [`checks/`](checks/README.md) | The pre-review check built from Fineract's rules, and the script a person uses to sign and submit |
| [`.agents/skills/`](.agents/skills) | Devin's step-by-step procedures: one for checking a bug, one for fixing it |
| [`devin/`](devin/README.md) | Everything else Devin is given: Knowledge, prompts, report formats, and its machine setup |
| [`pilot/`](pilot/README.md) | The control room: starts Devin sessions within a budget, writes the reports, scores the results |
| [`examples/`](examples/README.md) | What every report looks like, on made-up tickets |
| [`runs/`](runs/README.md) | Where the real runs will be recorded |
| [`tests/`](tests/) | 78 automated tests |

## Words used here

- **Devin**: Cognition's AI software engineer. It works in its own cloud computer.
- **Plain Devin**: Devin as a new customer would use it, given only the ticket and "open a pull request".
  The pilot compares it with **Devin with this deployment**, on the same bugs.
- **Pilot**: a short, measured trial before a customer commits. Here, about ten bugs for each side.
- **Session**: one task given to Devin, from start to finish.
- **ACU**: the unit Devin's usage is measured and billed in.
- **Skill**: a written procedure Devin follows, kept in a repository. **Knowledge**: short notes Devin
  recalls when they're relevant.
- **Snapshot**: a saved copy of Devin's computer, set up once, that every session starts from.
- **Backlog check**: Devin testing whether an old bug report still happens, without fixing anything.
- **Pre-review check**: a program that tests a change against Fineract's written rules before anyone reads
  it. A rule set to **block** stops the change until it's fixed; one set to **warn** only points it out.
- **Review packet**: one page per change, putting each claim Devin makes next to its evidence, with red
  flags wherever they disagree.
- **Dry run**: a rehearsal that goes through every step with a simulated Devin and spends nothing.
- **Docker**: a tool that runs software in sealed containers. Fineract now needs it just to compile.
- **Pull request**: a proposed change to the code, which maintainers review before accepting ("merging") it.
- **Maintainer** or **committer**: someone allowed to accept changes into Fineract.
- **JIRA ticket** (FINERACT-1234): Fineract's record of one bug or task.
- **Commit**: one saved change. A **signed** commit carries its author's digital signature, and Fineract
  requires one.
- **Assisted-By**: the line Fineract asks contributors to add to a commit when an AI tool helped write it.
- **Branch**, **fork**: working copies of the code where a change is prepared before it's proposed.
- **Test that fails because of the bug**: a small program that shows the bug happening. It fails while the
  bug exists and passes once it's fixed.
