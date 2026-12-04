"""Turn a run's session log and your review notes into the scorecard for the deck.

    python3 harness/score.py runs/pilot-1

Reads runs/<id>/sessions.jsonl (written by run_tickets.py) and runs/<id>/reviews.csv, which you fill in
as you review each branch. reviews.csv columns:

    arm, ticket, gate_blocked (yes/no), review_minutes, submitted (yes/no), pr_url, merged (yes/no/pending), notes

Cost per merged pull request divides every ACU the arm spent, failed sessions included, by the pull
requests that merged. That is what the customer pays for, so it is the number to defend.
"""

import argparse
import csv
import json
import pathlib
import statistics
import sys
from collections import Counter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import config as cfg  # noqa: E402
from run_tickets import read_log  # noqa: E402

YES = {"yes", "y", "true", "1"}


def read_reviews(run_dir):
    path = pathlib.Path(run_dir) / "reviews.csv"
    if not path.exists():
        return {}
    with path.open(newline="") as f:
        return {(row["arm"].strip(), row["ticket"].strip()): row for row in csv.DictReader(f) if row.get("ticket")}


def produced_change(record):
    output = record.get("structured_output")
    if isinstance(output, dict) and output.get("outcome"):
        return output["outcome"] == "ready_for_review"
    return bool(record.get("pull_requests"))


def arm_stats(records, reviews, usd_per_acu):
    known_acus = [r["acus_consumed"] for r in records if r.get("acus_consumed") is not None]
    acus_complete = len(known_acus) == len(records)
    total_acus = sum(known_acus)
    reviewed = [reviews[k] for k in ((r["arm"], r["ticket"]) for r in records) if k in reviews]
    gate_known = [row for row in reviewed if row.get("gate_blocked", "").strip()]
    minutes = [float(row["review_minutes"]) for row in reviewed if row.get("review_minutes", "").strip()]
    merged = sum(row.get("merged", "").strip().lower() in YES for row in reviewed)
    outcomes = Counter((r.get("structured_output") or {}).get("outcome", "no structured output")
                       if isinstance(r.get("structured_output"), dict) else "no structured output" for r in records)
    friction = Counter(item.get("category", "other") for r in records if isinstance(r.get("structured_output"), dict)
                       for item in r["structured_output"].get("friction", []))
    with_schema = [r for r in records if r.get("structured_output_requested")]
    return {
        "sessions": len(records),
        "dry_run": any(r.get("dry_run") for r in records),
        "acus_total": round(total_acus, 1) if acus_complete else None,
        "acus_median": round(statistics.median(known_acus), 1) if known_acus else None,
        "acus_known_for": f"{len(known_acus)}/{len(records)}",
        "produced_change": sum(produced_change(r) for r in records),
        "timed_out": sum(bool(r.get("timed_out")) for r in records),
        "outcomes": dict(outcomes),
        "structured_output_valid": (sum(not r.get("structured_output_errors") for r in with_schema), len(with_schema)),
        "reviewed": len(reviewed),
        "gate_passed": (sum(row["gate_blocked"].strip().lower() not in YES for row in gate_known), len(gate_known)),
        "review_minutes_median": round(statistics.median(minutes), 1) if minutes else None,
        "submitted": sum(row.get("submitted", "").strip().lower() in YES for row in reviewed),
        "merged": merged,
        "acus_per_merged_pr": round(total_acus / merged, 1) if merged and acus_complete else None,
        "usd_per_merged_pr": round(total_acus * usd_per_acu / merged, 2) if merged and acus_complete and usd_per_acu else None,
        "human_minutes_per_merged_pr": round(sum(minutes) / merged, 1) if merged and minutes else None,
        "friction": dict(friction),
    }


def fmt(value, suffix=""):
    if value is None:
        return "n/a"
    if isinstance(value, tuple):
        done, total = value
        return f"{done}/{total}" if total else "n/a"
    return f"{value}{suffix}"


def to_markdown(run_id, stats):
    arms = list(stats)
    rows = [
        ("Sessions", "sessions", ""), ("ACUs spent", "acus_total", ""), ("ACUs per session, median", "acus_median", ""),
        ("Produced a reviewable change", "produced_change", ""), ("Hit the polling timeout", "timed_out", ""),
        ("Structured output valid", "structured_output_valid", ""), ("Reviewed by a person", "reviewed", ""),
        ("Passed the pre-review check", "gate_passed", ""), ("Review minutes, median", "review_minutes_median", ""),
        ("Submitted upstream", "submitted", ""), ("Merged upstream", "merged", ""),
        ("**ACUs per merged PR**", "acus_per_merged_pr", ""), ("**Dollars per merged PR**", "usd_per_merged_pr", ""),
        ("**Human minutes per merged PR**", "human_minutes_per_merged_pr", ""),
    ]
    lines = [f"# Scorecard: {run_id}", ""]
    if any(s["dry_run"] for s in stats.values()):
        lines += ["> **DRY RUN.** No Devin session ran. These numbers only show the scorecard's shape.", ""]
    lines += ["| | " + " | ".join(arms) + " |", "|---|" + "---|" * len(arms)]
    for label, key, suffix in rows:
        lines.append(f"| {label} | " + " | ".join(fmt(stats[a][key], suffix) for a in arms) + " |")
    for arm in arms:
        if any(k != "no structured output" for k in stats[arm]["outcomes"]):
            lines += ["", f"**{arm} outcomes:** " + ", ".join(f"{k} {v}" for k, v in stats[arm]["outcomes"].items())]
        if stats[arm]["friction"]:
            lines += [f"**{arm} friction reported by Devin:** "
                      + ", ".join(f"{k} {v}" for k, v in stats[arm]["friction"].items())]
        if stats[arm]["acus_total"] is None and stats[arm]["sessions"]:
            lines += [f"_{arm}: ACUs known for {stats[arm]['acus_known_for']} sessions (the v1 API doesn't "
                      "report them), so cost per merged PR is left out._"]
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("run_dir")
    p.add_argument("--config")
    args = p.parse_args(argv)
    run_dir = pathlib.Path(args.run_dir)
    usd_per_acu = float(cfg.load(args.config)["devin"].get("usd_per_acu") or 0)

    finished = [r for r in read_log(run_dir).values() if r["event"] == "finished"]
    reviews = read_reviews(run_dir)
    by_arm = {}
    for record in finished:
        by_arm.setdefault(record["arm"], []).append(record)
    order = sorted(by_arm, key=lambda a: (a != "baseline", a))
    stats = {arm: arm_stats(by_arm[arm], reviews, usd_per_acu) for arm in order}

    (run_dir / "scorecard.json").write_text(json.dumps(stats, indent=2) + "\n")
    markdown = to_markdown(run_dir.name, stats)
    (run_dir / "scorecard.md").write_text(markdown)
    print(markdown)


if __name__ == "__main__":
    main()
