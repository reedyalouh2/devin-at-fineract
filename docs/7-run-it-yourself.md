# 7. Run it yourself

Everything runs on Python 3.11 or newer, using only its standard library, so there's nothing to install.
**Nothing spends money until you add `--live`.** Without it, a simulated Devin answers, and every result it
gives is marked DRY RUN.

## In five minutes, without Devin

```bash
git clone https://github.com/reedyalouh2/devin-at-fineract.git
```

```bash
cd devin-at-fineract
```

```bash
python3 -m unittest discover -s tests
```

Then rehearse the whole journey against the simulated Devin. Each command prints what it would send to
Devin and writes its output to `runs/dry-run-rehearsal/`, which git ignores.

```bash
python3 pilot/run_tickets.py --arm reproduce --tickets tickets.example.csv --run-id rehearsal
```

```bash
python3 pilot/backlog_report.py runs/dry-run-rehearsal --tickets tickets.example.csv
```

```bash
python3 pilot/run_tickets.py --arm deployed --tickets runs/dry-run-rehearsal/fix-candidates.csv --run-id rehearsal
```

```bash
python3 pilot/review_packet.py runs/dry-run-rehearsal
```

```bash
python3 pilot/score.py runs/dry-run-rehearsal
```

In order, those are the backlog check, its report, the fixes for the bugs it confirmed, the review
packets, and the scorecard. A few more things to try:

| Command | What it shows |
| --- | --- |
| `python3 pilot/sync_primitives.py --offline` | The Knowledge entries that would be uploaded to Devin |
| `python3 examples/make_examples.py` | Rebuilds [`examples/`](../examples/README.md) |
| `python3 discovery/draw_charts.py` | Redraws the charts from [`baseline.json`](../discovery/output/baseline.json) |
| `python3 checks/pre_review_check.py --repo-dir ~/src/fineract --base upstream/develop` | The pre-review check, on a branch in your own Fineract checkout |
| `python3 checks/calibrate.py --repo-dir ~/src/fineract --prs 40` | The check, run on the 40 most recently accepted changes |
| `python3 discovery/baseline_metrics.py --until 2026-12-03 --git-dir ~/src/fineract` | Measures the review pipeline again from GitHub |

## The live runbook

### Start these first, because they take days

- Ask for an Apache JIRA account, so you can comment on tickets.
- Set up commit signing for your GitHub account. Fineract rejects unsigned commits.
- Send [the introduction](guides/dev-list-intro.md) to dev@fineract.apache.org, and wait for replies before
  submitting anything.

### Settings

- Put your Devin API key in the `DEVIN_API_KEY` environment variable, never in a file.
- Copy `config.example.toml` to `config.toml`, then fill in your organization id, your fork of Fineract,
  the budget, your price per ACU, and the most exact `Assisted-By` value you can confirm.

### Then, in this order

1. **Learn what reviewers ask for.** Run `python3 discovery/mine_reviews.py --days 90` with a `GITHUB_TOKEN`
   set. Write the themes that qualify into [`devin/knowledge/review-lessons.md`](../devin/knowledge/review-lessons.md)
   and mark it ready.
2. **Shortlist bugs.** Run `python3 discovery/jira_candidates.py`, choose tickets from its output, and save
   them as `tickets.csv` (the columns are in [`tickets.example.csv`](../tickets.example.csv)). The
   [shortlist from 4 December](../discovery/output/jira_candidates.md) shows what it produces. Run it again
   on the day, so nothing claimed since slips in.
3. **Set up Devin's machine, steps 1 to 3** of [the machine setup](../devin/machine-setup.md): your fork,
   Java 25, Docker and a warm build. Check it with `verify_machine.sh --build-only`, which also confirms
   this kit isn't on the machine, and save that snapshot for plain Devin.
4. **Fix the starting point.** Bring your fork's `develop` up to date with Fineract's (GitHub's "Sync
   fork" button, or `git fetch upstream && git push origin upstream/develop:develop`), write down the
   commit, and don't update it again until the last session finishes. Every session branches from it, so
   both sides work on the same code.
5. **Run plain Devin** (the `baseline` mode) on every ticket:
   `python3 pilot/run_tickets.py --arm baseline --tickets tickets.csv --run-id pilot-1 --live`
6. **Finish the machine, steps 4 to 6**: the kit, the Knowledge upload (`python3 pilot/sync_primitives.py --apply`)
   and the full machine check. Save the snapshot only when every check passes.
7. **Run the backlog check** on the same tickets:
   `python3 pilot/run_tickets.py --arm reproduce --tickets tickets.csv --run-id pilot-1 --live`, then
   `python3 pilot/backlog_report.py runs/pilot-1 --tickets tickets.csv`. Check each draft comment against
   its evidence, and post the ones you agree with yourself.
8. **Fix the bugs that still happen:**
   `python3 pilot/run_tickets.py --arm deployed --tickets runs/pilot-1/fix-candidates.csv --run-id pilot-1 --live`
9. **Review and submit.** Run `python3 pilot/review_packet.py runs/pilot-1` and work through the queue it
   writes, following [Submitting a fix](guides/submitting-a-fix.md). Record each review in
   `runs/pilot-1/reviews.csv` (the columns are in [`runs/reviews.example.csv`](../runs/reviews.example.csv)).
10. **Learn from the maintainers.** Once they've reviewed, run `python3 pilot/learn_from_reviews.py runs/pilot-1`
   with a `GITHUB_TOKEN` set. Approve the drafts worth keeping and upload them with
   `python3 pilot/sync_primitives.py --apply`.
11. **Score it:** `python3 pilot/score.py runs/pilot-1`

The runner never starts a session that could take a mode past its budget for the run, and it can be
stopped and restarted at any time: it picks up the sessions it already started instead of starting them
again.

**Next:** [Decisions](decisions.md), the judgment calls behind all of this, or back to
[the documents](README.md).
