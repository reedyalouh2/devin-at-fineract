"""Measure how the customer's review pipeline behaves today.

From GitHub search: how many pull requests were merged or closed unmerged in the
window, how long merges took from opening, how outside contributors fare, and how
big the open review queue is. From a local git clone (optional): how many people
press the merge button, how many people wrote the accepted commits, and how many
commits disclose AI assistance.

    python3 discovery/baseline_metrics.py --git-dir ~/src/fineract

Names are withheld in everything it writes: committers become "Committer A" to "Committer G" by how
many merges they made, and authors are counted, not listed. The point is the pattern, not the person.
"""

import argparse
import datetime as dt
import json
import pathlib
import re
import statistics
import subprocess
import sys
from collections import Counter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from github import GitHub  # noqa: E402

def parse_time(value):
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def windows(start, end, days):
    """Split [start, end] into chunks so no single search hits GitHub's 1000-result cap."""
    cursor = start
    while cursor <= end:
        stop = min(cursor + dt.timedelta(days=days - 1), end)
        yield cursor, stop
        cursor = stop + dt.timedelta(days=1)


def collect(gh, query, start, end, chunk_days=10):
    seen = {}
    for a, b in windows(start, end, chunk_days):
        for item in gh.search_issues(f"{query}:{a.isoformat()}..{b.isoformat()}"):
            seen[item["number"]] = item
    return list(seen.values())


# Waiting-time bins for the chart in docs/img, in days from opening to merge.
WAIT_BINS = [(0, 1, "Under a day"), (1, 3, "1-3 days"), (3, 7, "3-7 days"), (7, 14, "1-2 weeks"),
             (14, 30, "2-4 weeks"), (30, 60, "1-2 months"), (60, None, "Over 2 months")]


def histogram(hours):
    """Counts per WAIT_BINS bin. A bin holds waits above its lower edge, up to and including its upper one."""
    return [{"label": label, "from_days": lo, "to_days": hi,
             "count": sum((lo == 0 or h > lo * 24) and (hi is None or h <= hi * 24) for h in hours)}
            for lo, hi, label in WAIT_BINS]


def percentile(values, pct):
    ordered = sorted(values)
    if not ordered:
        return None
    index = round(pct / 100 * (len(ordered) - 1))
    return ordered[index]


def merge_stats(merged):
    """Time from opening a pull request to merging it, overall and by GitHub's author association.

    Caution: GitHub reports most Apache committers as CONTRIBUTOR (they are rarely public
    members of the apache org), so the association is not an insider/outsider split.
    """
    hours = []
    by_group = {}
    for pr in merged:
        merged_at = pr["pull_request"].get("merged_at") or pr["closed_at"]
        h = (parse_time(merged_at) - parse_time(pr["created_at"])).total_seconds() / 3600
        hours.append(h)
        by_group.setdefault(pr.get("author_association", "UNKNOWN"), []).append(h)

    def summary(values):
        if not values:
            return {"count": 0}
        return {
            "count": len(values),
            "median_hours": round(statistics.median(values), 1),
            "p75_hours": round(percentile(values, 75), 1),
            "p90_hours": round(percentile(values, 90), 1),
            "share_within_1_day": round(sum(v <= 24 for v in values) / len(values), 3),
            "share_within_7_days": round(sum(v <= 24 * 7 for v in values) / len(values), 3),
            "days_histogram": histogram(values),
        }

    return {"all": summary(hours), "by_association": {k: summary(v) for k, v in sorted(by_group.items())}}


def git_lines(git_dir, *args):
    out = subprocess.run(["git", "-C", str(git_dir), *args], capture_output=True, text=True, check=True)
    return [line for line in out.stdout.splitlines() if line.strip()]


BOT = re.compile(r"\[bot\]|dependabot|renovate|github-actions", re.I)


def normalize_tool(trailer):
    t = trailer.strip().lower()
    for name in ("devin", "claude", "codex", "gpt", "copilot", "gemini", "cursor", "windsurf"):
        if name in t:
            return name
    return t or "unknown"


def git_stats(git_dir, start, end):
    since, until = start.isoformat(), (end + dt.timedelta(days=1)).isoformat()
    dates = git_lines(git_dir, "log", "--format=%cs")
    mergers = Counter(
        line.split("\t", 1)[0]
        for line in git_lines(git_dir, "log", "--merges", "--first-parent", f"--since={since}",
                              f"--until={until}", "--format=%an\t%s")
        if "\tMerge pull request #" in line
    )
    commits = git_lines(git_dir, "log", "--no-merges", f"--since={since}", f"--until={until}",
                        "--format=%an\x1f%ae\x1f%(trailers:key=Assisted-By,valueonly,separator=%x2C)")
    total = len(commits)
    tools, values = Counter(), Counter()
    assisted = 0
    people, bots, assisted_people, assisted_bots = set(), set(), set(), set()
    for line in commits:
        name, email, value = (line.split("\x1f") + ["", ""])[:3]
        is_bot = bool(BOT.search(name) or BOT.search(email))
        (bots if is_bot else people).add(name)
        if value.strip():
            assisted += 1
            (assisted_bots if is_bot else assisted_people).add(name)
            tools.update({normalize_tool(v) for v in value.split(",") if v.strip()})
            values.update({v.strip().lower() for v in value.split(",") if v.strip()})
    merges = sum(mergers.values())
    return {
        "history_starts": min(dates) if dates else None,
        # Ranked by merges and labelled by rank, so no name is ever written down.
        "merges_by_committer": {f"Committer {chr(65 + i)}": n for i, (_, n) in enumerate(mergers.most_common(10))},
        "top_merger_share": round(mergers.most_common(1)[0][1] / merges, 3) if merges else None,
        "non_merge_commits": total,
        "commit_authors": {"people": len(people), "bots": len(bots)},
        "commits_with_assisted_by": assisted,
        "assisted_by_share": round(assisted / total, 3) if total else None,
        "assisted_by_authors": {"people": len(assisted_people), "bots": len(assisted_bots)},
        "assisted_by_tools": dict(tools.most_common()),
        "assisted_by_values": dict(values.most_common(10)),  # exact values, such as a model's name and version
    }


def to_markdown(r):
    m, o = r["merged"], r["merged"]["time_to_merge"]
    lines = [
        f"# Baseline: {r['repo']}, {r['window']['start']} to {r['window']['end']}",
        "",
        f"_Generated {r['generated_at']} by discovery/baseline_metrics.py from GitHub search"
        + (" and git history" if r.get("git") else "") + "._",
        "",
        "## Review pipeline",
        "",
        f"- Pull requests merged: **{m['count']}** ({m['per_day']} a day)",
        f"- Closed without merging: **{r['closed_unmerged']['count']}** "
        f"({r['closed_unmerged']['share_of_closed']:.0%} of everything closed)",
        f"- Open right now (the review queue): **{r['open_now']}**",
        f"- Opening to merge, median: **{o['all'].get('median_hours')} h**, "
        f"75th percentile {o['all'].get('p75_hours')} h, 90th {o['all'].get('p90_hours')} h",
        f"- Merged within 1 day: {o['all'].get('share_within_1_day', 0):.0%}; "
        f"within 7 days: {o['all'].get('share_within_7_days', 0):.0%}",
        "",
        "| GitHub author association | Merged | Median hours to merge | Within 7 days |",
        "|---|---|---|---|",
    ]
    for group, s in o["by_association"].items():
        lines.append(f"| {group} | {s['count']} | {s['median_hours']} | {s['share_within_7_days']:.0%} |")
    lines += ["", "_GitHub labels most Apache committers CONTRIBUTOR, so this is not an "
              "insider/outsider split._"]
    counts = m["top_author_counts"]
    if counts:
        lines += ["", f"The {len(counts)} most active authors of merged pull requests (names withheld) wrote "
                  + (", ".join(map(str, counts[:-1])) + " and " if len(counts) > 1 else "")
                  + f"{counts[-1]} of them."]
    g = r.get("git")
    if g:
        lines += [
            "",
            "## Who merges, who writes, and AI disclosure (git history)",
            "",
            "| Merged by (names withheld) | Pull requests |",
            "|---|---|",
            *[f"| {k} | {v} |" for k, v in g["merges_by_committer"].items()],
            "",
            f"- The top merger pressed the button on **{g['top_merger_share']:.0%}** of merges.",
            f"- People who wrote the {g['non_merge_commits']} accepted commits: **{g['commit_authors']['people']}**, "
            f"plus {g['commit_authors']['bots']} bots that update dependencies.",
            f"- Commits with an `Assisted-By` trailer: **{g['commits_with_assisted_by']} of "
            f"{g['non_merge_commits']}** ({g['assisted_by_share']:.0%}), written by "
            f"{g['assisted_by_authors']['people']} people and {g['assisted_by_authors']['bots']} bots.",
            "- Tools named in those trailers: "
            + ", ".join(f"{k} ({v})" for k, v in g["assisted_by_tools"].items()),
            "- The most common exact values: "
            + ", ".join(f"`{k}` ({v})" for k, v in g.get("assisted_by_values", {}).items()),
        ]
        if g["history_starts"] and g["history_starts"] > r["window"]["start"]:
            lines.append(f"- Warning: the clone only goes back to {g['history_starts']}; "
                         "fetch more history for a complete count.")
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--repo", default="apache/fineract")
    p.add_argument("--days", type=int, default=60)
    p.add_argument("--until", help="last day of the window, YYYY-MM-DD (default: today, UTC)")
    p.add_argument("--git-dir", help="local clone of the repo, for merger and AI-disclosure stats")
    p.add_argument("--out-dir", default=str(pathlib.Path(__file__).resolve().parent / "output"))
    args = p.parse_args(argv)

    end = dt.date.fromisoformat(args.until) if args.until else dt.datetime.now(dt.timezone.utc).date()
    start = end - dt.timedelta(days=args.days - 1)
    gh = GitHub()

    base = f"repo:{args.repo} is:pr"
    merged = collect(gh, f"{base} is:merged merged", start, end)
    unmerged = collect(gh, f"{base} is:closed is:unmerged closed", start, end)
    open_now = gh.search_count(f"{base} is:open")

    authors = Counter(pr["user"]["login"] for pr in merged)
    closed = len(merged) + len(unmerged)
    report = {
        "repo": args.repo,
        "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "window": {"start": start.isoformat(), "end": end.isoformat(), "days": args.days},
        "merged": {
            "count": len(merged),
            "per_day": round(len(merged) / args.days, 1),
            "time_to_merge": merge_stats(merged),
            "top_author_counts": [n for _, n in authors.most_common(8)],  # counts only: names withheld
            "bot_authored": sum(pr["user"]["login"].endswith("[bot]") for pr in merged),
        },
        "closed_unmerged": {
            "count": len(unmerged),
            "share_of_closed": round(len(unmerged) / closed, 3) if closed else 0,
        },
        "open_now": open_now,
        "queries": {
            "merged": f"{base} is:merged merged:{start}..{end}",
            "closed_unmerged": f"{base} is:closed is:unmerged closed:{start}..{end}",
            "open": f"{base} is:open",
        },
    }
    if args.git_dir:
        report["git"] = git_stats(args.git_dir, start, end)

    out = pathlib.Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "baseline.json").write_text(json.dumps(report, indent=2) + "\n")
    (out / "baseline.md").write_text(to_markdown(report))
    print(to_markdown(report))


if __name__ == "__main__":
    main()
