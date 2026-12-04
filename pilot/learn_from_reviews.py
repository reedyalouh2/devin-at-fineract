"""After maintainers review the pull requests you submitted, turn what they said into the deployment's
next improvements.

    GITHUB_TOKEN=... python3 pilot/learn_from_reviews.py runs/pilot-1

Reads the pr_url column of runs/<id>/reviews.csv. For each pull request it reads what maintainers wrote
(not the submitter, not bots, not one-word approvals) and writes, in the run directory:

  learning.md         what reviewers asked for, by theme: rules Devin already had and still missed,
                      new lessons to teach it, and what Devin itself said slowed it down
  knowledge-drafts/   one draft Knowledge entry per new lesson, in the format devin/knowledge/ uses
  learning.json       per pull request: maintainer comments and change requests, which score.py adds
                      to the scorecard

Nothing here changes what Devin knows. A person edits a draft into one instruction with one example,
moves it to devin/knowledge/, sets `status: ready`, and runs pilot/sync_primitives.py --apply. A lesson
inferred from keyword matches alone would teach Devin noise.

Raw comments are cached in runs/<id>/cache/, which is git-ignored.
"""

import argparse
import csv
import json
import pathlib
import re
import sys
from collections import defaultdict

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE.parent / "discovery"))
from github import GitHub  # noqa: E402
from mine_reviews import THEMES, extract_comments, fetch_pr, is_bot  # noqa: E402
from run_tickets import read_log  # noqa: E402

PR_URL = re.compile(r"https://github\.com/([^/]+/[^/]+)/pull/(\d+)")
COVERED = {name: covered for name, _, covered in THEMES}


def submitted_prs(run_dir):
    path = pathlib.Path(run_dir) / "reviews.csv"
    if not path.exists():
        raise SystemExit(f"No {path}. Fill it in as you review and submit (see runs/reviews.example.csv).")
    with path.open(newline="") as f:
        rows = [row for row in csv.DictReader(f) if PR_URL.fullmatch((row.get("pr_url") or "").strip())]
    return [dict(row, pr_url=row["pr_url"].strip()) for row in rows]


def fetch(gh, pr_url, cache_dir):
    repo, number = PR_URL.fullmatch(pr_url).groups()
    meta_path = cache_dir / f"pr-{number}-meta.json"
    if meta_path.exists():
        pr = json.loads(meta_path.read_text())
    else:
        pr, _ = gh.get(f"/repos/{repo}/pulls/{number}")
        meta_path.write_text(json.dumps(pr))
    return pr, fetch_pr(gh, repo, int(number), cache_dir)


def pr_metrics(row, pr, raw):
    author = pr["user"]["login"]
    comments = extract_comments(pr, raw)
    change_requests = [r for r in raw.get("reviews", []) if r.get("state") == "CHANGES_REQUESTED"
                       and (r.get("user") or {}).get("login") not in (author, None)
                       and not is_bot((r.get("user") or {}).get("login", ""))]
    return {"arm": row.get("arm", "").strip(), "ticket": row.get("ticket", "").strip(),
            "merged": bool(pr.get("merged_at")), "maintainer_comments": len(comments),
            "changes_requested": len(change_requests)}, comments


def draft_entry(theme, examples):
    words = theme.replace("-", " ")
    quotes = "\n".join(f"- \"{e['quote']}\" ({e['url']})" for e in examples)
    return (f"---\nname: Fineract review lesson - {words}\n"
            f"trigger_description: When writing or changing apache/fineract code that involves {words}\n"
            f"status: draft\n---\n"
            f"Draft from pilot/learn_from_reviews.py. Replace this text with one instruction and one example, "
            f"then set status to ready.\n\nWhat maintainers said on pull requests Devin helped write:\n{quotes}\n")


def friction(run_dir):
    """What Devin said slowed it down, across every session in the run, grouped by category."""
    by_category = defaultdict(list)
    for record in read_log(pathlib.Path(run_dir)).values():
        output = record.get("structured_output")
        if record["event"] == "finished" and isinstance(output, dict):
            for item in output.get("friction", []):
                entry = (record["ticket"], item.get("detail", ""))
                if entry not in by_category[item.get("category", "other")]:
                    by_category[item.get("category", "other")].append(entry)
    return dict(by_category)


def plural(count, word):
    return f"{count} {word}" + ("" if count == 1 else "s")


def to_markdown(run_id, metrics, comments, frictions, drafts):
    by_theme = defaultdict(list)
    for c in comments:
        for theme in c["themes"] or ["(no theme matched)"]:
            by_theme[theme].append(c)
    missed = {t: cs for t, cs in by_theme.items() if COVERED.get(t)}
    new = {t: cs for t, cs in by_theme.items() if t in COVERED and not COVERED[t]}
    other = by_theme.get("(no theme matched)", [])
    merged = [m for m in metrics.values() if m["merged"]]
    total = sum(m["maintainer_comments"] for m in metrics.values())

    lines = [f"# What maintainers taught us: {run_id}", "",
             f"{plural(len(metrics), 'submitted pull request')} ({len(merged)} merged) drew "
             f"**{plural(total, 'maintainer comment')}** and "
             f"**{plural(sum(m['changes_requested'] for m in metrics.values()), 'change request')}**.", "",
             "| Pull request | Ticket | Merged | Maintainer comments | Change requests |", "|---|---|---|---|---|"]
    for url, m in metrics.items():
        lines.append(f"| {url} | {m['ticket']} | {'yes' if m['merged'] else 'no'} | {m['maintainer_comments']} "
                     f"| {m['changes_requested']} |")

    def quote_list(cs):
        return [f"- \"{' '.join(c['body'].split())[:280]}\" ([comment]({c['url']}))" for c in cs[:5]]

    lines += ["", "## Rules Devin had and still missed", "",
              "Fineract writes these down and Devin was told to follow them, yet a reviewer still had to ask. "
              "Turn each into a pre-review check rule or a line in the skill's checklist, where it can't be skipped.",
              ""]
    for theme, cs in sorted(missed.items(), key=lambda kv: -len(kv[1])):
        lines += [f"### {theme} ({len(cs)}): written down in {COVERED[theme]}", ""] + quote_list(cs) + [""]
    if not missed:
        lines += ["None.", ""]
    lines += ["## New lessons to teach Devin", "",
              "Nothing Devin reads covers these. Each has a draft Knowledge entry in `knowledge-drafts/`: edit it "
              "into one instruction with one example, move it to `devin/knowledge/`, set `status: ready`, and run "
              "`python3 pilot/sync_primitives.py --apply`.", ""]
    for theme, cs in sorted(new.items(), key=lambda kv: -len(kv[1])):
        lines += [f"### {theme} ({len(cs)}): draft in `knowledge-drafts/{drafts[theme]}`", ""] + quote_list(cs) + [""]
    if not new:
        lines += ["None.", ""]
    if other:
        lines += ["## Comments no theme matched", "", "Read these too: keyword themes miss things.", ""]
        lines += quote_list(other) + [""]
    lines += ["## What slowed Devin down, in its own words", "",
              "From the `friction` field of every session in this run. These are fixes to the machine and the setup, "
              "not to Devin's instructions.", ""]
    for category, items in sorted(frictions.items(), key=lambda kv: -len(kv[1])):
        lines += [f"**{category}** ({len(items)})", ""] + [f"- {t}: {d}" for t, d in items] + [""]
    if not frictions:
        lines += ["Nothing reported.", ""]
    return "\n".join(lines).rstrip() + "\n"


def learn(run_dir, gh):
    run_dir = pathlib.Path(run_dir)
    cache = run_dir / "cache"
    cache.mkdir(exist_ok=True)
    metrics, comments = {}, []
    for row in submitted_prs(run_dir):
        pr, raw = fetch(gh, row["pr_url"], cache)
        metrics[row["pr_url"]], found = pr_metrics(row, pr, raw)
        comments += found

    drafts_dir = run_dir / "knowledge-drafts"
    drafts = {}
    by_theme = defaultdict(list)
    for c in comments:
        for theme in c["themes"]:
            if theme in COVERED and not COVERED[theme]:
                by_theme[theme].append({"quote": " ".join(c["body"].split())[:280], "url": c["url"]})
    if by_theme:
        drafts_dir.mkdir(exist_ok=True)
    for theme, examples in by_theme.items():
        drafts[theme] = f"review-lesson-{theme}.md"
        (drafts_dir / drafts[theme]).write_text(draft_entry(theme, examples[:3]))

    (run_dir / "learning.json").write_text(json.dumps(metrics, indent=2, sort_keys=True) + "\n")
    report = to_markdown(run_dir.name, metrics, comments, friction(run_dir), drafts)
    (run_dir / "learning.md").write_text(report)
    return metrics, report


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("run_dir")
    args = p.parse_args(argv)
    _, report = learn(args.run_dir, GitHub())
    print(report)


if __name__ == "__main__":
    main()
