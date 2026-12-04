# Pilot

The control room. These scripts start Devin sessions within a budget, turn what Devin reports into
documents a person can act on, and score the result. Everything runs on Python's standard library.

**Nothing spends money until you add `--live`.** Without it, a simulated Devin answers every request, the
way the real API would, and everything it produces says DRY RUN.

## In the order a pilot uses them

| Step | Script | What it does | What it writes |
| --- | --- | --- | --- |
| Set up | [`sync_primitives.py`](sync_primitives.py) | Uploads the Knowledge entries a person has marked ready. Run twice, it updates rather than duplicates. | Devin's Knowledge, and their ids in `devin/ids.json` |
| Run | [`run_tickets.py`](run_tickets.py) | Starts one Devin session per ticket, in one of three modes, and records what happened | `runs/<id>/sessions.jsonl` |
| Backlog check | [`backlog_report.py`](backlog_report.py) | Turns the backlog check's results into a report for maintainers, with draft tracker comments, and lists the bugs worth fixing | `backlog-report.md`, `fix-candidates.csv` |
| Hand over | [`review_packet.py`](review_packet.py) | Puts each claim Devin makes next to its evidence, raises red flags where they disagree, and drafts the pull request text | `packets/` |
| Learn | [`learn_from_reviews.py`](learn_from_reviews.py) | Reads what maintainers said about submitted changes and sorts it into missed rules and new lessons | `learning.md`, `knowledge-drafts/` |
| Count | [`score.py`](score.py) | Builds the scorecard: what went in, what came out, and the cost per accepted fix | `scorecard.md` |

[Examples of every output](../examples/README.md) are in `examples/`, made from made-up tickets.

## The three modes

`run_tickets.py --arm <mode>` picks how Devin is run. Each mode is a section in
[`config.example.toml`](../config.example.toml).

| Mode | What Devin is told | Knowledge | Report format | Spending cap |
| --- | --- | --- | --- | --- |
| `reproduce` | The backlog check: does this bug still happen? Leave evidence, fix nothing. ([prompt](../devin/prompts/reproduce.md)) | This deployment's | [Checked](../devin/schemas/reproduction_result.schema.json) | 3 ACUs |
| `deployed` | Fix the bug, following the fix skill ([prompt](../devin/prompts/deployed.md)) | This deployment's | [Checked](../devin/schemas/ticket_result.schema.json) | 8 ACUs |
| `baseline` | Plain Devin: the ticket, "open a pull request", "follow the contributing guidelines" ([prompt](../devin/prompts/baseline.md)) | None | None | 8 ACUs |

## Safety built in

- **A budget for each mode in each run.** The runner won't start a session if what that mode has already
  spent, plus the caps of its sessions still running, plus this session's cap, could pass its budget. A
  session the runner stopped watching counts at its full cap, since it keeps running on Devin. Tickets the
  budget leaves out are listed in `not-started.json`, and the scorecard shows them.
- **It can stop and restart safely.** The log records each session the moment it starts, so a run that's
  interrupted picks up its sessions instead of starting them again.
- **Devin's reports are checked twice.** On arrival, each structured result is checked against its format
  ([`schema_check.py`](schema_check.py)), and any problems are recorded with it. Then the review packet
  checks Devin's claims against the evidence it reports. Neither proves the evidence is true, so the person
  who signs reruns it.
- **Instructions can't drift.** A fingerprint of each mode's prompt, skill and Knowledge is stored with
  every session, and the runner refuses to continue a run if any of them changed.
- **The API key stays out of files.** It's read from the `DEVIN_API_KEY` environment variable and never
  written anywhere.
- **Rehearsals never mix with evidence.** Dry runs go to `runs/dry-run-*`, which git ignores.

## The rest

| File | What it is |
| --- | --- |
| [`devin_client.py`](devin_client.py) | A small client for Devin's API: sessions (version 3 by default, version 1 supported) and Knowledge |
| [`fake_devin.py`](fake_devin.py) | The simulated Devin used by dry runs and tests. It rejects what the real API would reject. |
| [`schema_check.py`](schema_check.py) | Checks a result against its format, and checks the formats against the API's 64 KB limit |
| [`config.py`](config.py) | Reads `config.toml`, or the example config for dry runs |

The full runbook, in order, is in [Run it yourself](../docs/7-run-it-yourself.md).
