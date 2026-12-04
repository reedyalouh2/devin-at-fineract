# 2. What we found

Discovery came before any Devin session. Everything here comes from public data or from building Fineract
myself, and the numbers are in [`discovery/output/baseline.md`](../discovery/output/baseline.md).

## The work is waiting on people, not on code

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/who-merges-dark.svg">
  <img src="img/who-merges.svg" width="640" alt="Of 586 pull requests merged into Fineract's main branch from 5 October to 3 December 2026, one person merged 463 (79%). The other six merged 63, 31, 21, 4, 3 and 1.">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/wait-times-dark.svg">
  <img src="img/wait-times.svg" width="640" alt="Of 594 pull requests merged from 5 October to 3 December 2026, 50% waited more than a week from opening to merge: 16% under a day, 19% one to three days, 15% three to seven days, 17% one to two weeks, 17% two to four weeks, 8% one to two months, 8% over two months.">
</picture>

In 60 days Fineract accepted 594 changes, almost ten a day, and the queue never empties: 63 were waiting on
4 December. Seven people accepted changes, and one of them accepted 79%. That person's attention is the
project's real capacity. Half of accepted changes waited more than a week. That's ordinary for a busy open
project, but it means a change that needs a second round of review costs days, not minutes.

**What follows for the deployment:** the measure of success is accepted fixes per minute of a
maintainer's attention. More pull requests that need rework would make things worse.

## AI help is already normal here, on the project's terms

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/ai-disclosure-dark.svg">
  <img src="img/ai-disclosure.svg" width="640" alt="AI tools named in Assisted-By lines in 249 of 793 commits (31%): Claude 228, OpenAI tools 12, Google tools 5, Grok 3, GitHub Copilot 2, other 1, Devin 0.">
</picture>

Fineract's AI policy is short: AI tools may help, a person stays accountable, and each commit discloses the
tool with an `Assisted-By: TOOL-MODEL-VERSION` line. 31% of commits in the period carry one. The most
common value is a model's exact name and version, such as `claude-opus-5-5` (158 commits). Every one of
those commits has a person as its author: 47 different people, and no bots.

The project also prepares AI agents to contribute well. Its `AGENTS.md` gives agents the house rules, and
two skills, `fineract-testing` and `fineract-database`, teach agents how to test and how to change the
database schema. Devin reads both formats natively.

**What follows:** Devin isn't the first AI here, and it competes with tools contributors already use. Its
work has to arrive in exactly the shape the project accepts: written up by a person, signed, disclosed.

## What the docs don't say

I built Fineract from scratch, the way Devin's machine would, and found three things the contributor guide
doesn't mention.

1. **Compiling needs Docker.** Since FINERACT-2069 on 11 November 2026 (commit `b932dfdcb`), one build step
   (`:fineract-querydsl:querydslCodegen`) starts a PostgreSQL database in a Docker container to generate
   code from the schema. The core module depends on it, so without Docker nothing compiles. The contributor
   guide, last changed on 2 November, still says the unit tests "shouldn't need any special
   servers/services running" (`CONTRIBUTING.md` line 32) and "Docker is not required, though" (line 97).
   Anyone, person or agent, who sets up a machine by the guide fails on the first build, and nothing tells
   them why.
2. **The build asks for 12 GB of memory.** `gradle.properties` sets `-Xmx12g` together with a long list of
   `--add-exports` flags. A smaller machine needs a personal override that keeps every one of those flags,
   or a code checker called Error Prone breaks.
3. **The style check downloads its formatter the first time it runs.** On a machine without that network
   access, Spotless can't check style at all.

Each finding became part of Devin's machine setup ([`devin/machine-setup.md`](../devin/machine-setup.md)) and
of a check script Devin's machine must pass before it's saved
([`devin/machine/verify_machine.sh`](../devin/machine/verify_machine.sh)). The first one is also a small
documentation fix to offer upstream, and [the introduction to the mailing list](guides/dev-list-intro.md)
offers it.

## Testing the rules against the maintainers' own decisions

Before holding Devin to a pre-review check, I ran the check on the 40 changes the maintainers had most
recently accepted. A rule that blocks changes the maintainers accepted is a rule that disagrees with them.

**Result: it blocks none of the 40** ([`discovery/output/check_calibration.md`](../discovery/output/check_calibration.md)).
It took two corrections to get there. My first version of the rule about Fineract's newer command pattern
(`AGENTS.md`) raised 99 warnings on accepted code. I narrowed it to what `AGENTS.md` actually asks: new code
in features that already use the pattern. The rule should never have applied to test code either, and
with both fixes the warnings dropped to 0. The warnings that remain are advisory and match how maintainers
work: four large changes, three single-commit changes whose title differs from the commit, one change
without test updates, and one database migration.

**What follows:** the check is as strict as the customer and no stricter. A stricter check would only
create noise for the reviewers it's meant to protect.

## How these numbers were measured

| What | How |
| --- | --- |
| Period | 5 October to 3 December 2026 (60 days) |
| Changes accepted, waiting, closed | GitHub search: `repo:apache/fineract is:pr is:merged merged:<date range>`, split into 10-day windows to stay under GitHub's 1,000-result cap. The waiting count is a snapshot taken at 01:47 UTC on 4 December. |
| Time to acceptance | From a pull request's creation to its merge, for all 594 |
| Who accepted changes | Merge commits on the main branch in git history: 586 of them. GitHub counts 594 accepted pull requests; the other 8 don't appear as merge commits on the main branch. |
| AI disclosure | `Assisted-By` lines in the 793 commits that aren't merge commits. One commit can name more than one tool. |
| People | Distinct author names on those 793 commits: 108 people, plus 2 bots that update dependencies |

Two cautions. GitHub labels most Apache committers "contributor", so its author labels can't separate
insiders from outsiders. And names are withheld, in the charts and in the data behind them: the pattern
matters, not the person.

The scripts: [`baseline_metrics.py`](../discovery/baseline_metrics.py) measures,
[`draw_charts.py`](../discovery/draw_charts.py) draws, and [`calibrate.py`](../checks/calibrate.py) tests the
check against accepted changes. Each runs again with one command (see [Run it yourself](7-run-it-yourself.md)).
