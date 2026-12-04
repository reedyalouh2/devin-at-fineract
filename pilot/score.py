"""Turn a run's session log and your review notes into the scorecard.

    python3 pilot/score.py runs/pilot-1

Reads runs/<id>/sessions.jsonl (written by run_tickets.py) and runs/<id>/reviews.csv, which you fill in
as you review each branch. reviews.csv columns:

    arm, ticket, gate_blocked (yes/no), review_minutes, submitted (yes/no), pr_url, merged (yes/no/pending), notes

Every "per accepted fix" number divides everything one side spent, failed sessions included, by the fixes
the maintainers accepted (merged): ACUs, my review minutes, and the maintainers' comments on every pull
request submitted. That is what the customer pays for, in money and in attention, so it's what to defend.

The backlog check (the reproduce arm) fixes nothing, so it has no column of its own here; its report is
backlog_report.py. What it costs still counts: its ACUs, and the minutes a person spends checking its
evidence (reviews.csv rows with arm "reproduce"), are added to every arm except the baseline, which doesn't
use the check. That charges all of it to fixes, the conservative choice.

A number that can't be complete is left out, with the reason, rather than shown too low: when some sessions'
ACUs are unknown, when sessions have started and not finished, or when learning.json (written by
learn_from_reviews.py) lacks a submitted pull request. Tickets a mode never started because its budget ran
out (not-started.json) are shown, so two unequal lists are never compared quietly.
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
from review_packet import red_flags  # noqa: E402
from run_tickets import read_log  # noqa: E402

YES = {"yes", "y", "true", "1"}


def read_reviews(run_dir):
    path = pathlib.Path(run_dir) / "reviews.csv"
    if not path.exists():
        return {}
    with path.open(newline="") as f:
        return {(row["arm"].strip(), row["ticket"].strip()): row for row in csv.DictReader(f) if row.get("ticket")}


def finished_by_arm(run_dir):
    """Finished sessions per arm, and the backlog-check sessions apart. Those fix nothing, so counting them
    as fix attempts would make them failures; their ACUs are added to the arms that use the check instead."""
    by_arm, backlog = {}, []
    for record in read_log(pathlib.Path(run_dir)).values():
        if record["event"] != "finished":
            continue
        if record["arm"] == cfg.BACKLOG_ARM:
            backlog.append(record)
            continue
        by_arm.setdefault(record["arm"], []).append(record)
    return by_arm, backlog


def unfinished_by_arm(run_dir):
    """Sessions with a start and no finish yet: still running, or the runner stopped watching. They're
    spending ACUs the log doesn't show, so no cost can be complete until they're collected."""
    return Counter(r["arm"] for r in read_log(pathlib.Path(run_dir)).values() if r["event"] != "finished")


def read_not_started(run_dir):
    path = pathlib.Path(run_dir) / "not-started.json"
    return json.loads(path.read_text()) if path.exists() else {}


def backlog_summary(backlog, reviews, unfinished=0):
    """What the backlog check cost the arms that use it: its ACUs, and a person's minutes checking its
    evidence before the drafted comments are posted (reviews.csv rows with arm "reproduce")."""
    known = [r["acus_consumed"] for r in backlog if r.get("acus_consumed") is not None]
    minutes = [float(row["review_minutes"]) for (arm, _), row in reviews.items()
               if arm == cfg.BACKLOG_ARM and (row.get("review_minutes") or "").strip()]
    return {"checks": len(backlog), "acus": sum(known), "acus_unknown": len(backlog) - len(known),
            "unfinished": unfinished, "minutes": sum(minutes) if minutes else None}


NO_BACKLOG = {"checks": 0, "acus": 0.0, "acus_unknown": 0, "unfinished": 0, "minutes": None}


def claimed_ready(record):
    """Devin's own claim that the fix is done: its report says ready_for_review or, for plain Devin, which
    reports nothing structured, it opened a pull request on the fork. A claim, not a check."""
    output = record.get("structured_output")
    if isinstance(output, dict) and output.get("outcome"):
        return output["outcome"] == "ready_for_review"
    return bool(record.get("pull_requests"))


def ready_without_red_flags(record):
    output = record.get("structured_output")
    return (isinstance(output, dict) and output.get("outcome") == "ready_for_review"
            and not red_flags(output, record.get("structured_output_errors") or [], record.get("repro_branch")))


def arm_stats(records, reviews, usd_per_acu, learning=None, backlog=None, not_started=(), unfinished=0):
    """backlog: backlog_summary() for an arm that uses the check, else None. not_started: tickets the budget
    left out. unfinished: this arm's sessions started and not yet finished."""
    backlog = backlog or NO_BACKLOG
    known_acus = [r["acus_consumed"] for r in records if r.get("acus_consumed") is not None]
    total_acus = sum(known_acus) + backlog["acus"]
    cost_gaps = []
    if len(known_acus) < len(records):
        cost_gaps.append(f"ACUs are known for {len(known_acus)} of {len(records)} fix sessions (the v1 API "
                         "doesn't report them)")
    if backlog["acus_unknown"]:
        cost_gaps.append(f"ACUs are unknown for {backlog['acus_unknown']} backlog check(s)")
    if unfinished or backlog["unfinished"]:
        cost_gaps.append(f"{unfinished + backlog['unfinished']} session(s) have started and not finished: run "
                         "run_tickets.py again with this run id to collect them")
    reviewed = [reviews[k] for k in ((r["arm"], r["ticket"]) for r in records) if k in reviews]
    gate_known = [row for row in reviewed if row.get("gate_blocked", "").strip()]
    minutes = [float(row["review_minutes"]) for row in reviewed if row.get("review_minutes", "").strip()]
    total_minutes = sum(minutes) + (backlog["minutes"] or 0.0)
    minute_gaps = ([f"no minutes are recorded for checking the {backlog['checks']} backlog check(s) "
                    "(reviews.csv rows with arm reproduce)"] if backlog["checks"] and backlog["minutes"] is None else [])
    merged = sum(row.get("merged", "").strip().lower() in YES for row in reviewed)
    outcomes = Counter((r.get("structured_output") or {}).get("outcome", "no structured output")
                       if isinstance(r.get("structured_output"), dict) else "no structured output" for r in records)
    friction = Counter(item.get("category", "other") for r in records if isinstance(r.get("structured_output"), dict)
                       for item in r["structured_output"].get("friction", []))
    with_schema = [r for r in records if r.get("structured_output_requested")]
    pr_urls = [url for url in ((row.get("pr_url") or "").strip() for row in reviewed) if url]
    learned = [learning[url] for url in pr_urls if learning and url in learning]
    comment_gaps = ([f"maintainer comments are known for {len(learned)} of {len(pr_urls)} submitted pull "
                     "requests: run learn_from_reviews.py again"] if len(learned) < len(pr_urls) else [])
    comments_total = sum(m["maintainer_comments"] for m in learned)
    return {
        "sessions": len(records),
        "dry_run": any(r.get("dry_run") for r in records),
        "not_started": len(not_started),
        "unfinished": unfinished,
        "acus_total": None if cost_gaps else round(total_acus, 1),
        "acus_backlog_check": round(backlog["acus"], 1) if backlog["checks"] else None,
        "backlog_checks": backlog["checks"] or None,
        "acus_median": round(statistics.median(known_acus), 1) if known_acus else None,
        "acus_known_for": f"{len(known_acus)}/{len(records)}",
        "claimed_ready": sum(claimed_ready(r) for r in records),
        "ready_without_red_flags": sum(ready_without_red_flags(r) for r in records) if with_schema else None,
        "timed_out": sum(bool(r.get("timed_out")) for r in records),
        "outcomes": dict(outcomes),
        "structured_output_valid": (sum(not r.get("structured_output_errors") for r in with_schema), len(with_schema)),
        "reviewed": len(reviewed),
        "gate_passed": (sum(row["gate_blocked"].strip().lower() not in YES for row in gate_known), len(gate_known)),
        "review_minutes_median": round(statistics.median(minutes), 1) if minutes else None,
        "backlog_minutes": round(backlog["minutes"], 1) if backlog["minutes"] is not None else None,
        "submitted": sum(row.get("submitted", "").strip().lower() in YES for row in reviewed),
        "merged": merged,
        "maintainer_comments_median": (round(statistics.median([m["maintainer_comments"] for m in learned]), 1)
                                       if learned else None),
        "changes_requested": sum(m["changes_requested"] for m in learned) if learned else None,
        "maintainer_comments_per_merged_pr": (round(comments_total / merged, 1)
                                              if merged and pr_urls and not comment_gaps else None),
        "human_minutes_per_merged_pr": (round(total_minutes / merged, 1)
                                        if merged and minutes and not minute_gaps else None),
        "acus_per_merged_pr": round(total_acus / merged, 1) if merged and not cost_gaps else None,
        "usd_per_merged_pr": (round(total_acus * usd_per_acu / merged, 2)
                              if merged and not cost_gaps and usd_per_acu else None),
        "gaps": cost_gaps + minute_gaps + comment_gaps,
        "friction": dict(friction),
    }


def fmt(value, suffix=""):
    if value is None:
        return "n/a"
    if isinstance(value, tuple):
        done, total = value
        return f"{done}/{total}" if total else "n/a"
    return f"{value}{suffix}"


ARM_NAMES = {"baseline": "Plain Devin (`baseline`)", "deployed": "With this deployment (`deployed`)",
             cfg.BACKLOG_ARM: f"backlog check (`{cfg.BACKLOG_ARM}`)"}


def to_markdown(run_id, stats, not_started=None):
    arms = list(stats)
    rows = [
        ("Backlog checks run first", "backlog_checks"), ("Fix sessions", "sessions"),
        ("Not started: the budget ran out", "not_started"), ("Started, not finished yet", "unfinished"),
        ("ACUs spent, all included", "acus_total"), ("of which the backlog check", "acus_backlog_check"),
        ("ACUs per session, median", "acus_median"), ("Hit the polling timeout", "timed_out"),
        ("Devin said it was ready", "claimed_ready"),
        ("Devin's claims and evidence agree (no red flags)", "ready_without_red_flags"),
        ("Structured output valid", "structured_output_valid"), ("Reviewed by a person", "reviewed"),
        ("Passed the pre-review check", "gate_passed"), ("Review minutes per branch, median", "review_minutes_median"),
        ("Minutes checking the backlog report", "backlog_minutes"),
        ("Submitted upstream", "submitted"), ("Accepted upstream (merged)", "merged"),
        ("Maintainer comments per submitted change, median", "maintainer_comments_median"),
        ("Change requests from maintainers", "changes_requested"),
        ("**Maintainer comments per accepted fix**", "maintainer_comments_per_merged_pr"),
        ("**My review minutes per accepted fix**", "human_minutes_per_merged_pr"),
        ("**ACUs per accepted fix**", "acus_per_merged_pr"), ("**Dollars per accepted fix**", "usd_per_merged_pr"),
    ]
    optional = {"not_started", "unfinished"}  # shown only when they're not zero, since they should be
    lines = [f"# Scorecard: {run_id}", ""]
    if any(s["dry_run"] for s in stats.values()):
        lines += ["> **DRY RUN.** No Devin session ran. These numbers only show the scorecard's shape.", ""]
    for arm, tickets in sorted((not_started or {}).items()):
        lines += [f"> **Unequal lists.** The {ARM_NAMES.get(arm, f'`{arm}`')} budget ran out before "
                  f"{len(tickets)} ticket(s) started: {', '.join(tickets)}. Compare the two sides only on "
                  "tickets both reached.", ""]
    lines += ["| | " + " | ".join(ARM_NAMES.get(a, f"`{a}`") for a in arms) + " |", "|---|" + "---|" * len(arms)]
    for label, key in rows:
        if key in optional and not any(stats[a][key] for a in arms):
            continue
        lines.append(f"| {label} | " + " | ".join(fmt(stats[a][key]) for a in arms) + " |")
    for arm in arms:
        if any(k != "no structured output" for k in stats[arm]["outcomes"]):
            lines += ["", f"**{arm} outcomes:** " + ", ".join(f"{k} {v}" for k, v in stats[arm]["outcomes"].items())]
        if stats[arm]["friction"]:
            lines += [f"**{arm} friction reported by Devin:** "
                      + ", ".join(f"{k} {v}" for k, v in stats[arm]["friction"].items())]
        for gap in stats[arm]["gaps"]:
            lines += ["", f"_{arm}: {gap}, so the numbers that depend on it are left out (n/a) rather than "
                      "shown too low._"]
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("run_dir")
    p.add_argument("--config")
    args = p.parse_args(argv)
    run_dir = pathlib.Path(args.run_dir)
    usd_per_acu = float(cfg.load(args.config)["devin"].get("usd_per_acu") or 0)

    by_arm, backlog_records = finished_by_arm(run_dir)
    unfinished = unfinished_by_arm(run_dir)
    not_started = read_not_started(run_dir)
    reviews = read_reviews(run_dir)
    backlog = backlog_summary(backlog_records, reviews, unfinished.get(cfg.BACKLOG_ARM, 0))
    if backlog_records:
        print(f"{len(backlog_records)} backlog-check session(s) ({backlog['acus']:g} ACUs known) are counted in the "
              f"cost of every arm but the baseline. Their own report: python3 pilot/backlog_report.py {run_dir}")
    arms = (set(by_arm) | set(unfinished) | set(not_started)) - {cfg.BACKLOG_ARM}
    order = sorted(arms, key=lambda a: (a != "baseline", a))
    learning_path = run_dir / "learning.json"
    learning = json.loads(learning_path.read_text()) if learning_path.exists() else {}
    # Plain Devin doesn't get the backlog check, so none of its cost lands on that side.
    stats = {arm: arm_stats(by_arm.get(arm, []), reviews, usd_per_acu, learning,
                            backlog=backlog if arm != "baseline" and backlog_records else None,
                            not_started=not_started.get(arm, ()), unfinished=unfinished.get(arm, 0))
             for arm in order}

    (run_dir / "scorecard.json").write_text(json.dumps(stats, indent=2) + "\n")
    markdown = to_markdown(run_dir.name, stats, not_started)
    (run_dir / "scorecard.md").write_text(markdown)
    print(markdown)


if __name__ == "__main__":
    main()
