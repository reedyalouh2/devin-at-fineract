# Account brief: Apache Fineract

_Written before the first Devin session. Numbers are from 2026-10-05 to 2026-12-03 unless noted, from
`discovery/baseline_metrics.py` and Fineract's own repository at `develop` 5a3879187._

## Who the customer is

Apache Fineract is an open-source core banking platform: loans, savings, accounting and reporting, aimed at
financial inclusion. It is a Java 25, Spring Boot, multi-module Gradle build.

| Role | Who | What they want from this deployment |
| --- | --- | --- |
| Decision makers | The Project Management Committee and committers, who merge | Fixes they would have wanted anyway, that cost less review time than they save |
| Reviewers | Seven people merged in the window; one merged 79% of pull requests | Pull requests that pass CI the first time and need no rework |
| Contributors | 110 people authored commits in the window | Not to be crowded out; clear tickets get fixed |
| Me, the deployed engineer | The accountable submitter for everything Devin writes | Devin's work merged without lowering the bar |

There is no contract. The project's equivalent of a buyer is the committer who presses merge, and their
time is the budget.

## How work flows today

1. A bug or task is filed in Apache JIRA (`FINERACT-####`).
2. A contributor opens a pull request whose title starts with that key. CI checks the ticket is Open or
   In Progress, every commit is signed, and then runs about 18 jobs after the core build: integration tests
   on PostgreSQL, MySQL and MariaDB, Cucumber, API and generated-client compatibility, Liquibase safety,
   Sonar and more (`.github/workflows/full-build-ci.yml`).
3. A committer reviews and merges with a merge commit, never squash, so each commit must stand on its own.

| Measure | Value |
| --- | --- |
| Pull requests merged | 594, about 9.9 a day |
| Closed without merging | 36 (6% of everything closed) |
| Waiting for review now | 71 |
| Opening to merge | median 7.0 days; 75th percentile 17.7 days; 90th 53.4 days |
| Merged within a day / a week | 16% / 50% |
| Merges by the busiest committer | 79% |
| Commits that disclose AI assistance | 249 of 793 (31%); 228 of them name Claude |
| Commits that name Devin | 0 |

## What this means

- **The scarce resource is reviewer attention, not code.** One person merges four in five pull requests.
  A deployment that adds pull requests needing rework makes the customer worse off. Success is measured in
  merged pull requests per reviewer-minute, not pull requests opened.
- **The customer is already AI-forward.** About a third of commits are AI-assisted, there is an AI policy,
  and `AGENTS.md` plus two skills (`fineract-testing`, `fineract-database`) onboard agents. Devin isn't
  replacing a manual process. It competes with how contributors already use AI, so it has to be better
  at what reviewers care about.
- **Speed is the visible pain.** Half of all pull requests wait more than a week. A branch that passes CI
  and needs no review round is the most direct help available.

## Rules the deployment must keep

| Rule | Enforced by |
| --- | --- |
| Every commit signed | CI: `verify-commits.yml` runs `scripts/verify-signed-commits.sh --strict` |
| Title `FINERACT-<n>: <Imperative verb> ...`, ticket Open or In Progress | CI: `pr-title-check.yml` |
| AI use disclosed with `Assisted-By:`; a person accountable for correctness | `CONTRIBUTING.md` > AI Policy |
| Single-commit PR: commit subject equals PR title | `CONTRIBUTING.md` > Pull Requests |
| No "code dump" pull requests | `CONTRIBUTING.md`, Pull Request Size Limit wiki page |
| Logging, Lombok and error-handling rules | `CONTRIBUTING.md` > How We Code; Checkstyle, Spotless, Error Prone |
| New write paths use `CommandDispatcher` where the feature already does | `AGENTS.md` |
| Security issues go to the private list | `SECURITY.md` |

The signing and accountability rules decide the architecture: Devin never submits. It pushes a branch to my
fork, I review it, become the author, sign it and submit it (`docs/submission-workflow.md`). That matches how
the project's AI-assisted commits already look: authored by people, with an `Assisted-By` trailer.

## What the docs don't say

- **Compiling needs Docker.** Since FINERACT-2069 (2026-11-11), `:fineract-querydsl:querydslCodegen` starts
  PostgreSQL 17 with Testcontainers, and `fineract-core` depends on it. `CONTRIBUTING.md` (last changed
  2026-11-02) still says unit tests need no services (line 32) and that Docker is not required (line 97).
  I hit this on my first build.
- **Gradle asks for a 12 GB heap**, so smaller machines need a user-level override that keeps the
  `--add-exports` flags, or Error Prone breaks.
- **Spotless downloads the Eclipse formatter on first use**, so a machine without that network access can't
  run the style check.

Each is a fix to make in Devin's machine setup, and the first is a documentation fix worth sending upstream.

## Success criteria (proposed; mine to defend)

| Criterion | Target |
| --- | --- |
| Merged pull requests from Devin-assisted work | 5 in the pilot |
| Devin branches that pass the pre-review check at handoff | 80% or more |
| Merged with no change requested by a reviewer | 60% or more |
| CI failures caused by signing, title or style | 0 |
| Cost per merged pull request, failed sessions included | Reported, with the dollar figure at my plan's price |
| My review time per merged pull request | Reported; it should fall between baseline and deployed |

## Risks

| Risk | Mitigation |
| --- | --- |
| Maintainers see AI pull requests as noise | Introduce the effort on the dev list first; at most 3 open at a time; every one reviewed and signed by me |
| A wrong fix in money arithmetic | Reproduce with a failing test first; Devin stops and asks on business-rule ambiguity; I review every line |
| Picking tickets someone else is doing | The shortlist skips assigned or claimed tickets and those with open pull requests |
| A security issue fixed in public | Security-looking tickets are left out; `SECURITY.md` process |
| ACU spend | Cap per session, budget per run, dry runs before live runs |
| Baseline made to look bad | Same tickets, same machine; baseline prompt is what a busy maintainer would type; failures count in cost for both |
