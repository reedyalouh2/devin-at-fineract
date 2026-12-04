# Devin at Apache Fineract

A deployment of Devin, Cognition's AI software engineer, at a real customer: the
[Apache Fineract](https://github.com/apache/fineract) project, an open-source core banking platform.
I treat the project as a paying customer: learn how work gets done today, make Devin succeed inside the
customer's rules, and measure the result in the customer's terms. Those terms are merged pull requests,
reviewer time and cost per merged pull request.

## Where things stand (2026-12-04)

| Part | State |
| --- | --- |
| Discovery: how Fineract's review pipeline performs today | Done, from real data: [`discovery/output/baseline.md`](discovery/output/baseline.md) |
| Pre-review check built from Fineract's own rules | Done, tested, and calibrated: it blocks none of the 40 most recent merged pull requests ([`discovery/output/gate_calibration.md`](discovery/output/gate_calibration.md)) |
| Devin primitives: skill, Knowledge, structured output, machine setup, prompts | Written; not uploaded yet |
| Harness: sessions, ACU budget, run log, scorecard | Runs end to end against a fake Devin API; `--live` once the Devin quota resets |
| Baseline and deployed runs, reviews, upstream pull requests | Not started: needs Devin quota and a person |

## What discovery found

From GitHub and git history, 2026-10-05 to 2026-12-03:

- **594 pull requests merged** (9.9 a day), **71 waiting** for review. The median pull request took
  **7 days** to merge; a quarter took **18 days or more**, a tenth **53 days or more**.
- **One committer merged 79%** of them. Reviewer time is the bottleneck, not code.
- **31% of commits disclose AI assistance** (`Assisted-By:` trailers); 92% of those name Claude.
  **None name Devin.**
- Every commit must be signed, every pull request title must name a JIRA ticket that is Open or In
  Progress, and a person must be accountable for AI-assisted work. CI enforces the first two. Out of
  the box, Devin's pull requests would fail CI before anyone reads them.
- **Fineract hasn't compiled without Docker since 2026-11-11** (FINERACT-2069 added a Testcontainers step
  to the build), but `CONTRIBUTING.md` still says Docker isn't required. A contributor or agent without
  Docker running fails on the first build, and the docs won't tell them why.
- The project already onboards agents: `AGENTS.md` plus two skills in `.agents/skills`, which Devin
  loads natively.

More in [`docs/account-brief.md`](docs/account-brief.md).

## How the deployment works

```mermaid
flowchart LR
    J[JIRA bugs] -->|jira_candidates.py<br/>scored with reasons| T[tickets.csv<br/>chosen by a person]
    T -->|run_tickets.py<br/>ACU cap + run budget| D[Devin session<br/>skill + Knowledge]
    D -->|pre-review check<br/>agent profile| B[branch on the fork<br/>+ structured result]
    B --> R[person reviews,<br/>becomes author, signs]
    R -->|pre-review check<br/>submit profile| P[pull request<br/>on apache/fineract]
    P --> C[Fineract CI and<br/>maintainer review]
    C --> S[score.py:<br/>cost per merged PR]
```

| Devin primitive | Where | What it does here |
| --- | --- | --- |
| Skill | [`.agents/skills/fineract-ticket-to-pr`](.agents/skills/fineract-ticket-to-pr/SKILL.md) | The procedure: reproduce with a failing test, smallest fix, verify, report. Devin finds it when this repository is on its machine. |
| Knowledge | [`devin/knowledge`](devin/knowledge) | Only what Fineract's repository doesn't already say: submission guardrails, build facts, reviewers' unwritten rules. |
| Structured output | [`devin/schemas/ticket_result.schema.json`](devin/schemas/ticket_result.schema.json) | A result the harness validates and scores, including a `friction` list that feeds setup fixes and product feedback. |
| ACU limits | [`config.example.toml`](config.example.toml) | A cap per session and a budget per run. |
| Machine | [`devin/machine-setup.md`](devin/machine-setup.md) | Java 25, Docker, warm Gradle cache, and a check script to run before taking the snapshot. |
| Sessions API | [`harness/devin_client.py`](harness/devin_client.py) | v1 or v3; v3 reports ACUs per session. |

## Repository map

| Path | What |
| --- | --- |
| `discovery/` | Baseline metrics, review-comment mining, JIRA ticket shortlist |
| `gate/` | The pre-review check, its calibration against merged pull requests, and the submission script |
| `devin/` | Knowledge, prompts, schema, machine setup |
| `.agents/skills/` | The deployment skill |
| `harness/` | Devin API client, fake API, ticket runner, Knowledge sync, scorecard |
| `runs/` | Run logs and scorecards; dry runs stay out of git |
| `docs/` | Account brief, deck outline, decisions, submission workflow, dev-list email |

## Try it now, without Devin

```bash
python3 -m unittest discover -s tests
python3 harness/run_tickets.py --arm deployed --tickets tickets.example.csv
python3 harness/sync_primitives.py --offline
python3 gate/pre_review_check.py --repo-dir ~/src/fineract --base upstream/develop --profile agent
```

Dry runs print the exact prompt and request, play each session through a fake Devin API and write a log
under `runs/dry-run-*`. Nothing leaves your machine.

## Runbook

Do these first, because some take days:

- Ask for an Apache JIRA account, so you can comment on tickets and file the Docker documentation bug.
- Set up commit signing for your GitHub account. Fineract rejects unsigned commits.
- Send the introduction in [`docs/dev-list-intro.md`](docs/dev-list-intro.md) to dev@fineract.apache.org
  and wait for replies before opening any pull request.

Then:

1. `discovery/mine_reviews.py`, then turn the qualifying themes into `devin/knowledge/review-lessons.md`.
2. `discovery/jira_candidates.py`, then copy the tickets you choose into `tickets.csv`.
3. Machine setup steps 1 to 3 in [`devin/machine-setup.md`](devin/machine-setup.md).
4. `harness/run_tickets.py --arm baseline --tickets tickets.csv --run-id pilot-1 --live`
5. Machine setup steps 4 to 6, including `harness/sync_primitives.py --apply`.
6. `harness/run_tickets.py --arm deployed --tickets tickets.csv --run-id pilot-1 --live`
7. Review every branch and record it in `runs/pilot-1/reviews.csv` (template:
   [`runs/reviews.example.csv`](runs/reviews.example.csv)). Submit the good ones with
   [`docs/submission-workflow.md`](docs/submission-workflow.md).
8. `harness/score.py runs/pilot-1`

Set `DEVIN_API_KEY` in your environment, never in a file. Copy `config.example.toml` to `config.toml`
for your organization id, fork and budget.

Everything here uses only the Python 3.11+ standard library.
