# Runs

Each live pilot run gets a folder here, named by its run id, for example `runs/pilot-1/`. It's the
evidence behind every result the pilot reports, so it's committed. **There are no live runs yet:** my
Devin quota ran out before they could start. [Run it yourself](../docs/7-run-it-yourself.md) is the
runbook for when they do.

## What a run folder holds

Written as the run goes, in this order:

| File | Written by | What it is |
| --- | --- | --- |
| `sessions.jsonl` | [`run_tickets.py`](../pilot/run_tickets.py) | The run log: a line when each Devin session starts, and a line when it finishes with everything Devin reported. Both the backlog check and the fixes are logged here. |
| `backlog-report.md`, `fix-candidates.csv` | [`backlog_report.py`](../pilot/backlog_report.py) | What the backlog check found, and the bugs worth fixing |
| `packets/` | [`review_packet.py`](../pilot/review_packet.py) | A review packet for each fix, and the queue |
| `reviews.csv` | Me, by hand | My review of each branch: whether the check blocked it, minutes spent, whether I submitted it, the pull request, and whether it was accepted ([format](reviews.example.csv)) |
| `learning.md`, `learning.json`, `knowledge-drafts/` | [`learn_from_reviews.py`](../pilot/learn_from_reviews.py) | What the maintainers' comments taught us |
| `scorecard.md`, `scorecard.json` | [`score.py`](../pilot/score.py) | The scorecard |

[`examples/`](../examples/README.md) shows each of these files, filled in with made-up tickets.

## What stays out

- **Rehearsals.** Dry runs write to `runs/dry-run-<id>/`, which git ignores, so a rehearsal can never be
  mistaken for evidence.
- **People's words, in full.** The pull request comments `learn_from_reviews.py` reads are cached in
  `runs/<id>/cache/`, which git ignores. Only counts, themes and short linked quotes are written out.
