# Discovery

Before Devin touched anything, these scripts measured how Fineract works today, from public data only.
What they found is written up in [What we found](../docs/2-what-we-found.md).

## What's here

| File | What it does | Status |
| --- | --- | --- |
| [`baseline_metrics.py`](baseline_metrics.py) | Measures the review pipeline: how many changes were accepted, how long they waited, who accepted them, and how many commits disclose AI help | **Run.** Results in [`output/baseline.md`](output/baseline.md) |
| [`draw_charts.py`](draw_charts.py) | Draws the three charts from those results, in a light and a dark version | **Run.** Charts in [`docs/img/`](../docs/img) |
| [`mine_reviews.py`](mine_reviews.py) | Reads reviewers' comments on accepted changes and finds what they keep asking for, quoting each theme with links | **Ready.** It needs a GitHub token to read about 400 reviews. |
| [`jira_candidates.py`](jira_candidates.py) | Shortlists open bugs that suit Devin, giving its reasons for each score, and leaves out anything claimed, in progress or security-related | **Ready.** Apache's bug tracker wasn't reachable from my build machine. |
| [`github.py`](github.py) | A small GitHub client the other scripts share | |
| [`output/`](output) | The results: [`baseline.md`](output/baseline.md) and its data, and [`check_calibration.md`](output/check_calibration.md), the pre-review check tested against 40 accepted changes | |

## Run them

```bash
python3 discovery/baseline_metrics.py --until 2026-12-03 --git-dir ~/src/fineract
```

```bash
python3 discovery/draw_charts.py
```

```bash
GITHUB_TOKEN=... python3 discovery/mine_reviews.py --until 2026-12-03 --days 90
```

```bash
GITHUB_TOKEN=... python3 discovery/jira_candidates.py
```

`--git-dir` points at a clone of apache/fineract, which the merge and AI-disclosure counts read. Without a
GitHub token the scripts still work on public data, only more slowly.

## Two rules these scripts follow

- **Names are withheld.** Committers appear as "Committer A" to "Committer G", ranked by merges, and
  authors are counted, never listed. The point is the pattern, not the person.
- **People's words stay local.** Review comments are public, but they're people's words. The raw comments
  are cached in `output/cache/`, which git ignores, and only counts, themes and short linked quotes are
  written out.
