"""Shortlist open Fineract JIRA tickets that suit Devin, with the reasons for each score.

    GITHUB_TOKEN=... python3 discovery/jira_candidates.py

Reads Apache JIRA's public REST API and GitHub search, and writes two files to discovery/output/:
jira_candidates.md, the shortlist for people to read, and jira_candidates.csv, in the same columns as
tickets.csv plus score, reasons and why a ticket was left out. Choosing the tickets is your call: copy the
rows you pick into tickets.csv. The CSV holds each ticket's full text, which is people's words, so git
ignores it. Nobody is named in either file: a ticket is only marked as taken.

Left out: anything that looks security-related (it goes through SECURITY.md, not public pull requests),
tickets someone is visibly working on, and tickets an open pull request already mentions. Only Open and In
Progress tickets are fetched, because Fineract's CI rejects pull requests for tickets in any other status.
"""

import argparse
import csv
import datetime as dt
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from github import GitHub  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent / "output"
JIRA = "https://issues.apache.org/jira"
DEFAULT_JQL = ('project = FINERACT AND status in (Open, "In Progress") AND issuetype = Bug '
               "AND resolution = Unresolved ORDER BY updated DESC")
FIELDS = "summary,description,status,issuetype,priority,labels,components,assignee,created,updated,comment"
COLUMNS = ["ticket_key", "summary", "description", "jira_url", "open_prs", "score", "reasons", "excluded",
           "status", "assigned", "updated"]
LEFT_OUT = [("assigned,", "Assigned to someone, and updated in the last 90 days"),
            ("working on it", "Someone said in a recent comment that they're working on it"),
            ("open pull request", "An open pull request already mentions it"),
            ("security", "Looks security-related, so it goes through SECURITY.md instead")]

REPRO = re.compile(r"steps to reproduce|expected (result|behaviou?r|output)|actual (result|behaviou?r|output)|"
                   r"reproduc|stack ?trace|exception in", re.IGNORECASE)
CODE = re.compile(r"\b[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]+){2,}\b|/api/v1/[a-z]|\.java\b")
BIG = re.compile(r"\b(epic|fsip|design|refactor\w*|migrat\w*|upgrade|support for|new feature|implement\w*|"
                 r"redesign|overhaul)\b", re.IGNORECASE)
SECURITY = re.compile(r"\bCVE-\d|vulnerab|\bsecurity\b|\bXSS\b|injection|privilege", re.IGNORECASE)
CLAIMED = re.compile(r"working on (it|this)|i('| a)m on it|i will (take|pick|work)|assign (it|this) to me|"
                     r"raised a pr|opened a pr|github\.com/apache/fineract/pull/\d+", re.IGNORECASE)


def parse_time(value):
    return dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%f%z")


def score_ticket(issue, now, open_prs=()):
    """Returns (score, reasons, excluded_reason or ''). Pure, so the rules are easy to test and argue about."""
    f = issue["fields"]
    summary, description = f.get("summary") or "", f.get("description") or ""
    text = f"{summary}\n{description}"
    updated, created = parse_time(f["updated"]), parse_time(f["created"])
    labels = " ".join(f.get("labels") or []) + " " + " ".join(c.get("name", "") for c in f.get("components") or [])

    if SECURITY.search(text) or SECURITY.search(labels):
        return 0, [], "looks security-related: report through SECURITY.md, not a public pull request"
    if open_prs:
        return 0, [], "an open pull request already mentions it"
    # Who is working on a ticket matters only as a yes or no, so nobody is ever named in the output.
    if f.get("assignee") and (now - updated).days < 90:
        return 0, [], f"assigned, and updated {(now - updated).days} days ago"
    for comment in (f.get("comment") or {}).get("comments", [])[-5:]:
        days = (now - parse_time(comment["created"])).days
        if days < 90 and CLAIMED.search(comment.get("body") or ""):
            return 0, [], f"someone said {days} days ago that they're working on it"

    score, reasons = 0, []
    if REPRO.search(text):
        score += 2
        reasons.append("has steps, expected/actual behaviour or a stack trace")
    if CODE.search(text):
        score += 1
        reasons.append("names a class, file or endpoint")
    if 150 <= len(description) <= 6000:
        score += 1
        reasons.append("description is detailed but not sprawling")
    elif len(description) < 150:
        score -= 1
        reasons.append("description too thin to act on")
    if BIG.search(summary):
        score -= 2
        reasons.append("summary sounds like a feature or refactor, not a bug fix")
    if (now - created).days > 3 * 365 and (now - updated).days > 365:
        score -= 1
        reasons.append("old and quiet: check it isn't already fixed")
    return score, reasons, ""


def fetch_jira(jql, limit, opener=urllib.request.urlopen):
    issues, start = [], 0
    while len(issues) < limit:
        query = urllib.parse.urlencode({"jql": jql, "startAt": start, "maxResults": min(100, limit - len(issues)),
                                        "fields": FIELDS})
        request = urllib.request.Request(f"{JIRA}/rest/api/2/search?{query}",
                                         headers={"Accept": "application/json", "User-Agent": "devin-at-fineract"})
        with opener(request, timeout=60) as response:
            page = json.load(response)
        issues += page.get("issues", [])
        start += len(page.get("issues", []))
        if not page.get("issues") or start >= page.get("total", 0):
            break
    return issues


def open_prs_mentioning(gh, repo, key):
    items = gh.search_issues(f'repo:{repo} is:pr is:open "{key}"')
    return [item["html_url"] for item in items if re.search(rf"\b{re.escape(key)}\b", item.get("title", "") + " "
                                                            + (item.get("body") or ""))]


def to_row(issue, score, reasons, excluded, open_prs):
    f = issue["fields"]
    return {"ticket_key": issue["key"], "summary": f.get("summary") or "",
            "description": (f.get("description") or "")[:6000], "jira_url": f"{JIRA}/browse/{issue['key']}",
            "open_prs": " ".join(open_prs), "score": score, "reasons": "; ".join(reasons), "excluded": excluded,
            "status": (f.get("status") or {}).get("name", ""), "assigned": "yes" if f.get("assignee") else "",
            "updated": f["updated"][:10]}


def cell(text):
    return " ".join(str(text).split()).replace("|", "\\|")


def to_markdown(rows, now, check_prs, top=25):
    """The shortlist for people to read. Ticket text stays in the CSV, which git ignores: it's people's words."""
    kept = [r for r in rows if not r["excluded"]]
    left = len(rows) - len(kept)
    lines = [f"# Bug shortlist: Apache Fineract, {now.day} {now:%B %Y}", "",
             "_From discovery/jira_candidates.py: open bugs in Fineract's tracker, scored by how ready each is for an "
             "agent to reproduce and fix. Choosing which to work on stays a person's call. Nobody is named: a ticket "
             "is only marked as taken._", "",
             f"**{len(rows)} open bugs** were read. **{left}** were left out, so nobody's work is duplicated and no "
             f"security problem is fixed in public. **{len(kept)}** remain.", "",
             "| Left out because | Bugs |", "|---|---|"]
    lines += [f"| {label} | {sum(key in r['excluded'] for r in rows)} |" for key, label in LEFT_OUT]
    lines += ["", f"## The {min(top, len(kept))} highest-scoring candidates", "",
              "| Score | Ticket | Summary | Why |", "|---|---|---|---|"]
    lines += [f"| {r['score']} | [{r['ticket_key']}]({r['jira_url']}) | {cell(r['summary'])} | {cell(r['reasons'])} |"
              for r in kept[:top]]
    lines += ["", "**How the score works:** 2 points for steps to reproduce, expected and actual behaviour, or a stack "
              "trace; 1 for naming a class, file or endpoint; 1 for a detailed description, or minus 1 for a thin one; "
              "minus 2 if it sounds like a feature or a refactor; minus 1 if it's old and quiet, because it may already "
              f"be fixed. Only the {check_prs} highest-scoring candidates were checked for open pull requests."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--jql", default=DEFAULT_JQL)
    p.add_argument("--limit", type=int, default=300, help="most tickets to fetch from JIRA")
    p.add_argument("--check-prs", type=int, default=60, help="check GitHub for open pull requests on the top N")
    p.add_argument("--repo", default="apache/fineract")
    args = p.parse_args(argv)

    now = dt.datetime.now(dt.timezone.utc)
    issues = fetch_jira(args.jql, args.limit)
    # JIRA returns the most recently updated first; the sort is stable, so ties keep that order.
    scored = sorted(((issue, *score_ticket(issue, now)) for issue in issues), key=lambda x: (bool(x[3]), -x[1]))
    gh, rows = GitHub(), []
    for i, (issue, score, reasons, excluded) in enumerate(scored):
        prs = []
        if not excluded and i < args.check_prs:
            prs = open_prs_mentioning(gh, args.repo, issue["key"])
            time.sleep(2.1)  # GitHub allows 30 searches a minute
            if prs:
                score, reasons, excluded = score_ticket(issue, now, prs)
        rows.append(to_row(issue, score, reasons, excluded, prs))
    rows.sort(key=lambda r: (bool(r["excluded"]), -r["score"]))

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "jira_candidates.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    (OUT / "jira_candidates.md").write_text(to_markdown(rows, now, args.check_prs))
    kept = [r for r in rows if not r["excluded"]]
    print(f"{len(issues)} tickets fetched, {len(kept)} candidates, {len(rows) - len(kept)} left out. "
          f"Top 10:")
    for r in kept[:10]:
        print(f"  {r['score']:>2}  {r['ticket_key']}  {r['summary'][:80]}")
    print(f"Wrote {OUT / 'jira_candidates.md'} to read, and {OUT / 'jira_candidates.csv'}: copy the rows you "
          "choose into tickets.csv.")


if __name__ == "__main__":
    main()
