# Examples

**Everything in this folder is made up.** The tickets (FINERACT-9901 to 9905), Devin's results and the
maintainers' comments were invented to show what each report looks like. Nothing here happened, and every
file says so at the top.

The reports themselves are real: [`make_examples.py`](make_examples.py) feeds the invented results through
the same scripts a live run uses. So each file has exactly the shape and wording a maintainer or reviewer
would see. An automated test rebuilds this folder and fails if any file here no longer matches what the
scripts produce.

## The backlog check: [`backlog-check/`](backlog-check)

Devin checked three open bugs against today's code, fixing nothing.

| File | What it is |
| --- | --- |
| [`backlog-report.md`](backlog-check/backlog-report.md) | **Start here.** One bug still happens and has a failing test, one no longer happens and has the commit that probably fixed it, and one is too vague to test, with questions for its reporter. Then the drafted comment for each ticket, which a person checks and posts. |
| [`fix-candidates.csv`](backlog-check/fix-candidates.csv) | The bugs worth fixing, with the branch that holds each one's failing test. It's the list the fix step starts from. |
| [`sessions.jsonl`](backlog-check/sessions.jsonl) | The run log: one line when each Devin session starts and one when it finishes, with everything Devin reported |

## The fixes, the hand-over and the lessons: [`fix-run/`](fix-run)

Devin fixed two bugs. One fix is sound, and one only claims to be.

| File | What it is |
| --- | --- |
| [`packets/README.md`](fix-run/packets/README.md) | **Start here.** The review queue, with the branch that has no red flags first |
| [`packets/FINERACT-9901.md`](fix-run/packets/FINERACT-9901.md) | A clean review packet: each claim next to its evidence, and the steps to check it by hand before signing |
| [`packets/FINERACT-9901.pr.md`](fix-run/packets/FINERACT-9901.pr.md) | The pull request description, drafted in Fineract's own template, every checklist box left for the person to tick |
| [`packets/FINERACT-9905.md`](fix-run/packets/FINERACT-9905.md) | A packet with six red flags. Devin said "high confidence", but no test failed before its fix, none was added, and the one it ran failed. |
| [`reviews.csv`](fix-run/reviews.csv) | My review notes: minutes spent, whether I submitted, and whether the maintainers accepted it |
| [`learning.md`](fix-run/learning.md) | What the maintainers' comments taught us: a rule Devin had and still missed, a new lesson, and what slowed Devin down |
| [`knowledge-drafts/review-lesson-money-and-rounding.md`](fix-run/knowledge-drafts/review-lesson-money-and-rounding.md) | The new lesson, drafted as a Knowledge entry for a person to edit and approve |
| [`learning.json`](fix-run/learning.json) | The same numbers for the scorecard: comments and change requests per pull request |
| [`sessions.jsonl`](fix-run/sessions.jsonl) | The run log |

The example stops before the scorecard. A scorecard compares plain Devin with this deployment, and made-up
numbers for that comparison could too easily be mistaken for a result. [Measuring success](../docs/5-measuring-success.md#the-scorecard)
explains every row instead.

## Rebuild them

```bash
python3 examples/make_examples.py
```

Run it after changing any script that writes one of these reports, and commit what changes.
