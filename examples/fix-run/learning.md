> **Illustration.** Made-up tickets and results, run through the real scripts to show what this file looks like. Nothing here happened, and links to tickets, sessions, branches and pull requests lead nowhere. See [the examples](../README.md).

# What maintainers taught us: fix-run

1 submitted pull request (1 merged) drew **2 maintainer comments** and **1 change request**.

| Pull request | Ticket | Merged | Maintainer comments | Change requests |
|---|---|---|---|---|
| https://github.com/apache/fineract/pull/99001 | FINERACT-9901 | yes | 2 | 1 |

## Rules Devin had and still missed

Fineract writes these down and Devin was told to follow them, yet a reviewer still had to ask. Turn each into a pre-review check rule or a line in the skill's checklist, where it can't be skipped.

### tests (1): written down in CONTRIBUTING.md > Code Coverage; fineract-testing skill

- "Please also add a unit test for a loan with no interest, not just the daily case." ([comment](https://github.com/apache/fineract/pull/99001#discussion-1))

## New lessons to teach Devin

Nothing Devin reads covers these. Each has a draft Knowledge entry in `knowledge-drafts/`: edit it into one instruction with one example, move it to `devin/knowledge/`, set `status: ready`, and run `python3 pilot/sync_primitives.py --apply`.

### money-and-rounding (1): draft in `knowledge-drafts/review-lesson-money-and-rounding.md`

- "Please take the BigDecimal scale from the loan's currency settings instead of hardcoding two decimal places. Some currencies use none." ([comment](https://github.com/apache/fineract/pull/99001#review-1))

## What slowed Devin down, in its own words

From the `friction` field of every session in this run. These are fixes to the machine and the setup, not to Devin's instructions.

**build** (1)

- FINERACT-9901: Spotless needed network access on first use to download its formatter.
