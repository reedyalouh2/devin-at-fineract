# 1. The customer

_This is the account brief, written before the first Devin session. Numbers cover 5 October to 3 December
2026 unless noted. They come from [`discovery/baseline_metrics.py`](../discovery/baseline_metrics.py) and from
Fineract's own repository, at commit `5a3879187` on its main development branch._

## Who Fineract is

[Apache Fineract](https://github.com/apache/fineract) is open-source core banking software: loans, savings
accounts, accounting and reporting. Banks, credit unions and microfinance institutions build their services
on it. It's a verified [Digital Public Good](https://www.digitalpublicgoods.net/r/apache-fineract), and it
describes its own purpose this way: "By making robust banking technology openly available, it lowers
barriers for institutions and innovators to reach underserved and unbanked populations."

It belongs to the Apache Software Foundation. A Project Management Committee steers it, and a small group
of committers decides which changes go in. It's written in Java and is a large codebase, with dozens of
modules and an automated test suite that runs against three different databases.

## Who the people are

| Role | Who | What they want from this deployment |
| --- | --- | --- |
| **Decision makers** | The Project Management Committee and the committers | Fixes they would have wanted anyway, that cost less review time than they save |
| **Reviewers** | 7 people merged changes in the period; one of them merged 79% | Changes that pass the automated checks the first time and need no second round |
| **Contributors** | 108 people wrote accepted changes in the period | Not to be crowded out; their bugs fixed |
| **Institutions and their customers** | Whoever runs Fineract in production | Correct money arithmetic; reported bugs actually fixed |
| **Me**, the deployed engineer | The person accountable for everything Devin writes | Devin's work accepted without lowering the bar |

There's no contract. The nearest thing this project has to a buyer is the committer who presses merge, so
their time is the budget.

## How a change gets in today

1. Someone reports a bug or asks for a change in Apache's issue tracker, JIRA. Each report gets a number,
   such as `FINERACT-2690`.
2. A contributor proposes a change: a pull request whose title starts with that number. Automated checks
   confirm the ticket is open and that every commit is signed. Then they run about 18 jobs after the main
   build, including integration tests on PostgreSQL, MySQL and MariaDB, compatibility checks for the API,
   database-migration safety and code-quality scans.
3. A committer reviews it and accepts it. Each commit in the change stays separate in the project's
   history (Fineract merges changes and never squashes them), so each one has to make sense on its own.

| Measure | Value |
| --- | --- |
| Pull requests accepted | 594, about 9.9 a day |
| Closed without being accepted | 36, or 6% of everything closed |
| Waiting for review | 63, on 4 December 2026 |
| Time from proposal to acceptance | Median 7 days. A quarter took 18 days or more, and a tenth 53 days or more. |
| Accepted within a day / within a week | 16% / 50% |
| Accepted by the busiest committer | 79% |
| Commits that disclose AI help | 249 of 793 (31%), and 228 of those name Claude |
| Commits that name Devin | 0 |

## What this means

- **The scarce resource is reviewers' attention, not code.** One person accepts four out of every five
  changes. A deployment that adds changes needing rework leaves the customer worse off. So success means
  accepted fixes per minute of a reviewer's time, not pull requests opened.
- **The customer already works with AI.** About a third of commits are AI-assisted. There's a written AI
  policy, and the repository has an `AGENTS.md` file and two agent skills (`fineract-testing` and
  `fineract-database`) to help AI agents contribute well. Devin isn't replacing a manual process here. It
  competes with how contributors already use AI, so it has to be better at what reviewers care about.
- **Waiting is the visible pain.** Half of all accepted changes waited more than a week. A change that
  passes every check and needs no second round of review is the most direct help Devin can offer.

## The rules every change must follow

| Rule | In plain words | Enforced by |
| --- | --- | --- |
| Every commit signed | Each change carries its author's digital signature | Automated check `verify-commits.yml`, which runs `scripts/verify-signed-commits.sh --strict` |
| Title `FINERACT-<n>: <Verb> ...`, ticket open | Every change points to an open ticket | Automated check `pr-title-check.yml` |
| AI use disclosed, a person accountable | Add `Assisted-By: TOOL-MODEL-VERSION`; the person submitting answers for correctness | `CONTRIBUTING.md`, AI Policy section |
| One-commit change: its first line equals the title | Keeps the history readable | `CONTRIBUTING.md`, Pull Requests section |
| No "code dumps" | Changes small enough to review | `CONTRIBUTING.md` and the project's pull request size limit |
| Logging, Lombok and error-handling rules | House style for Java code | `CONTRIBUTING.md`, How We Code; enforced in part by Checkstyle, Spotless and Error Prone |
| New write operations use `CommandDispatcher` where the feature already does | A newer internal pattern replacing an older one | `AGENTS.md` |
| Security problems reported privately | Never fixed in public first | `SECURITY.md` |

The signing and accountability rules decide the architecture. **Devin never submits anything.** It pushes
a branch to my copy of the code. I review it, become its author, sign it and submit it ([how](guides/submitting-a-fix.md)).
That's how the project's AI-assisted commits already look: written by people, with an `Assisted-By` line.

## Why this customer

Banks are already deploying Devin. In July 2025, Goldman Sachs began piloting it, describing a "hybrid
workforce" in which people supervise the Devins ([CNBC](https://www.nbcchicago.com/news/business/money-report/goldman-sachs-is-piloting-its-first-autonomous-coder-in-major-ai-milestone-for-wall-street/3787263/),
[Fortune](https://fortune.com/2025/07/14/goldman-sachs-ai-powered-software-engineer-devin-new-employee-increase-productivity-fears-of-job-replacement/)).
A bank's codebase is private. Fineract has the same shape in public: real money arithmetic, strict rules
about who may change what, an AI policy, and a public history to measure against.

## Risks

| Risk | How it's handled |
| --- | --- |
| Maintainers see AI-written changes as noise | Introduce the effort on the mailing list first. At most three open at a time. A person reviews and signs every one. |
| A wrong fix in money arithmetic | Prove the bug with a failing test first. Devin stops and asks when a business rule is unclear. A person reviews every line. |
| Working on a ticket someone else is doing | The shortlist skips tickets assigned to someone and updated in the last 90 days, tickets someone has said they're working on, and, among the 60 best candidates, those an open pull request mentions. Devin's prompt lists any open pull request for its ticket, and Devin stops if there is one. |
| Fixing a security problem in public | Tickets that look security-related are left out; `SECURITY.md` applies. |
| Spending too much | A cap per session, a budget for each mode in a run, and dry runs before live runs |
| A comparison rigged against plain Devin | The same tickets and the same starting code for both, on machines that can build Fineract. Plain Devin gets the prompt a busy maintainer would actually type. Failures count in the cost for both. |

**Next:** [2. What we found](2-what-we-found.md)
