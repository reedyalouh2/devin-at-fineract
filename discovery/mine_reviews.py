"""Find what Fineract's reviewers keep asking for, from review comments on merged pull requests.

    GITHUB_TOKEN=... python3 discovery/mine_reviews.py --until 2026-12-03 --days 90

Writes discovery/output/review_lessons.md: each theme with how many comments, reviewers and pull
requests raised it, whether CONTRIBUTING.md, AGENTS.md or a skill already covers it, and example quotes
with links. A person turns the qualifying themes into Knowledge (devin/knowledge/review-lessons.md).
This script doesn't write Knowledge itself: a lesson inferred from keyword matches would teach Devin noise.

Raw comments are cached in discovery/output/cache/, which is git-ignored. They are public, but they are
people's words, so only the aggregated report is meant to be committed.
"""

import argparse
import datetime as dt
import json
import pathlib
import re
import sys
from collections import defaultdict

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from baseline_metrics import collect  # noqa: E402
from github import GitHub  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent / "output"

# (theme, pattern, where the rule is already written down, or None)
THEMES = [
    ("tests", r"\btests?\b|\bcoverage\b|\bassert", "CONTRIBUTING.md > Code Coverage; fineract-testing skill"),
    ("logging", r"\blog(ger|ging)?\b|\bLOG\.|slf4j", "CONTRIBUTING.md > Logging"),
    ("exceptions", r"exception|\bthrows?\b|\bcatch\b", "CONTRIBUTING.md > Error Handling"),
    ("lombok", r"lombok|@(Getter|Setter|Data|Builder|RequiredArgsConstructor)\b", "CONTRIBUTING.md > Lombok"),
    ("money-and-rounding", r"BigDecimal|rounding|MathContext|\bMoney\b|\bscale\b|precision", None),
    ("dates-and-business-date", r"LocalDate|business ?date|DateUtils|time ?zone|ZonedDateTime|\bnow\(\)", None),
    ("command-processing", r"CommandWrapper|JsonCommand|CommandDispatcher|command handler|FSIP-5|@CommandType",
     "AGENTS.md > Command processing"),
    ("database-and-liquibase", r"liquibase|changeset|changelog|migration|\bindex\b|\bcolumn\b|\bDDL\b",
     "fineract-database skill"),
    ("api-compatibility", r"backwards? compatib|breaking change|swagger|openapi|@Schema\b|api change", None),
    ("scope", r"unrelated|separate (pr|pull request|ticket|jira)|out of scope|another pr|split (this|the) pr",
     "CONTRIBUTING.md > Pull Requests"),
    ("naming-and-readability", r"\brename\b|\bnaming\b|readab|magic number|\bconstant\b|duplicat", None),
    ("null-handling", r"\bnull\b|\bOptional\b|\bNPE\b|NullPointer", None),
    ("transactions-and-performance", r"@Transactional|transaction|\bN\+1\b|performance|\bquery\b|lazy", None),
]
COMPILED = [(name, re.compile(pattern, re.IGNORECASE), covered) for name, pattern, covered in THEMES]
BOTS = {"coderabbitai", "sonarqubecloud", "github-actions", "copilot-pull-request-reviewer", "copilot",
        "codecov", "dependabot", "renovate"}
TRIVIAL = re.compile(r"^\s*(lgtm|thanks?( you)?|thx|\+1|done|fixed|ok(ay)?|nice|approved?)[.!]*\s*$", re.IGNORECASE)


def is_bot(login):
    return not login or login.endswith("[bot]") or login.lower() in BOTS


def classify(body):
    return [name for name, pattern, _ in COMPILED if pattern.search(body)]


def extract_comments(pr, raw):
    """Reviewer comments on one pull request, without bots, the author's own replies or one-word notes."""
    author = pr["user"]["login"]
    comments = []
    for kind in ("review_comments", "reviews", "issue_comments"):
        for c in raw.get(kind, []):
            login = (c.get("user") or {}).get("login", "")
            body = (c.get("body") or "").strip()
            if is_bot(login) or login == author or len(body) < 20 or TRIVIAL.match(body):
                continue
            comments.append({"pr": pr["number"], "reviewer": login, "kind": kind, "path": c.get("path"),
                             "url": c.get("html_url"), "body": body, "themes": classify(body)})
    return comments


def aggregate(comments, min_reviewers=2, min_prs=3, examples=3):
    themes = {name: {"comments": 0, "reviewers": set(), "prs": set(), "examples": []} for name, _, _ in THEMES}
    for c in comments:
        for name in c["themes"]:
            t = themes[name]
            t["comments"] += 1
            t["reviewers"].add(c["reviewer"])
            t["prs"].add(c["pr"])
            if len(t["examples"]) < examples and all(e["pr"] != c["pr"] for e in t["examples"]):
                t["examples"].append({"pr": c["pr"], "reviewer": c["reviewer"], "url": c["url"],
                                      "quote": " ".join(c["body"].split())[:280]})
    covered = {name: cov for name, _, cov in THEMES}
    result = []
    for name, t in themes.items():
        if not t["comments"]:
            continue
        result.append({"theme": name, "comments": t["comments"], "reviewers": len(t["reviewers"]),
                       "prs": len(t["prs"]), "covered_by": covered[name],
                       "qualifies": len(t["reviewers"]) >= min_reviewers or len(t["prs"]) >= min_prs,
                       "examples": t["examples"]})
    return sorted(result, key=lambda r: (-r["prs"], -r["comments"]))


def to_markdown(rows, window, pr_count, comment_count):
    lines = [f"# What Fineract reviewers ask for ({window})", "",
             f"_{comment_count} reviewer comments on {pr_count} merged pull requests, from "
             "discovery/mine_reviews.py. Themes come from keyword matches, so read the quotes before trusting a "
             "count. Reviewers are counted, not named._", "",
             "| Theme | Pull requests | Reviewers | Comments | Already written down in | Candidate lesson? |",
             "|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['theme']} | {r['prs']} | {r['reviewers']} | {r['comments']} | "
                     f"{r['covered_by'] or '**nowhere**'} | {'yes' if r['qualifies'] and not r['covered_by'] else 'no'} |")
    for r in rows:
        lines += ["", f"## {r['theme']}", ""]
        # The link leads to the comment; the reviewer's name stays out of what this repository writes down.
        lines += [f"- On [#{e['pr']}]({e['url']}): \"{e['quote']}\"" for e in r["examples"]]
    return "\n".join(lines) + "\n"


def fetch_pr(gh, repo, number, cache_dir):
    path = cache_dir / f"pr-{number}.json"
    if path.exists():
        return json.loads(path.read_text())
    base = f"/repos/{repo}"
    raw = {"review_comments": list(gh.paginate(f"{base}/pulls/{number}/comments")),
           "reviews": list(gh.paginate(f"{base}/pulls/{number}/reviews")),
           "issue_comments": list(gh.paginate(f"{base}/issues/{number}/comments"))}
    path.write_text(json.dumps(raw))
    return raw


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--repo", default="apache/fineract")
    p.add_argument("--days", type=int, default=90)
    p.add_argument("--until", help="last day, YYYY-MM-DD (default: today, UTC)")
    p.add_argument("--max-prs", type=int, default=400, help="newest N merged pull requests at most")
    args = p.parse_args(argv)

    end = dt.date.fromisoformat(args.until) if args.until else dt.datetime.now(dt.timezone.utc).date()
    start = end - dt.timedelta(days=args.days - 1)
    gh = GitHub()
    prs = collect(gh, f"repo:{args.repo} is:pr is:merged merged", start, end)
    prs = sorted(prs, key=lambda pr: pr["closed_at"], reverse=True)[: args.max_prs]
    cache = OUT / "cache"
    cache.mkdir(parents=True, exist_ok=True)

    comments = []
    for i, pr in enumerate(prs, 1):
        comments += extract_comments(pr, fetch_pr(gh, args.repo, pr["number"], cache))
        if i % 25 == 0:
            print(f"{i}/{len(prs)} pull requests read", file=sys.stderr)
    rows = aggregate(comments)
    with (cache / "review_comments.jsonl").open("w") as f:
        f.writelines(json.dumps(c) + "\n" for c in comments)
    report = to_markdown(rows, f"{start} to {end}", len(prs), len(comments))
    (OUT / "review_lessons.md").write_text(report)
    print(report)


if __name__ == "__main__":
    main()
