import datetime as dt
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "discovery"))
import baseline_metrics  # noqa: E402
import draw_charts  # noqa: E402
import jira_candidates as jira  # noqa: E402
import mine_reviews as mine  # noqa: E402

FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures"
NOW = dt.datetime(2026, 12, 3, tzinfo=dt.timezone.utc)


class JiraCandidatesTest(unittest.TestCase):
    def setUp(self):
        self.issues = {i["key"]: i for i in json.loads((FIXTURES / "jira_search.json").read_text())["issues"]}

    def score(self, key, open_prs=()):
        return jira.score_ticket(self.issues[key], NOW, open_prs)

    def test_good_bug_scores_high(self):
        score, reasons, excluded = self.score("FINERACT-9001")
        self.assertEqual(excluded, "")
        self.assertEqual(score, 4)
        self.assertEqual(len(reasons), 3)

    def test_exclusions(self):
        self.assertIn("security", self.score("FINERACT-9002")[2])
        self.assertIn("assigned", self.score("FINERACT-9003")[2])
        self.assertIn("working on it", self.score("FINERACT-9004")[2])
        self.assertIn("open pull request", self.score("FINERACT-9001", ["https://github.com/apache/fineract/pull/1"])[2])

    def test_nobody_is_named(self):
        rows = []
        for key, issue in self.issues.items():
            score, reasons, excluded = self.score(key)
            rows.append(jira.to_row(issue, score, reasons, excluded, []))
        written = json.dumps(rows) + jira.to_markdown(rows, NOW, 60)
        for name in ("A Contributor", "B Contributor"):
            self.assertNotIn(name, written)
        self.assertEqual(next(r for r in rows if r["ticket_key"] == "FINERACT-9003")["assigned"], "yes")

    def test_summary_counts_what_was_left_out_and_lists_candidates(self):
        rows = [jira.to_row(issue, *self.score(key), []) for key, issue in self.issues.items()]
        report = jira.to_markdown(rows, NOW, 60)
        self.assertIn("**5 open bugs** were read. **3** were left out", report)
        self.assertIn("| Assigned to someone, and updated in the last 90 days | 1 |", report)
        self.assertIn("| Looks security-related, so it goes through SECURITY.md instead | 1 |", report)
        self.assertIn("[FINERACT-9001](https://issues.apache.org/jira/browse/FINERACT-9001)", report)
        self.assertNotIn("FINERACT-9002", report)  # left-out tickets are counted, not listed

    def test_feature_shaped_old_ticket_scores_low(self):
        score, reasons, excluded = self.score("FINERACT-9005")
        self.assertEqual(excluded, "")
        self.assertLess(score, 0)
        self.assertTrue(any("feature" in r for r in reasons))
        self.assertTrue(any("old" in r for r in reasons))

    def test_fetch_paginates(self):
        page = json.loads((FIXTURES / "jira_search.json").read_text())
        pages = [dict(page, issues=page["issues"][:3]), dict(page, startAt=3, issues=page["issues"][3:])]
        urls = []

        def opener(request, timeout):
            urls.append(request.full_url)
            return io.BytesIO(json.dumps(pages[len(urls) - 1]).encode())

        issues = jira.fetch_jira(jira.DEFAULT_JQL, 100, opener=opener)
        self.assertEqual(len(issues), 5)
        self.assertIn("startAt=3", urls[1])

    def test_row_matches_ticket_columns(self):
        row = jira.to_row(self.issues["FINERACT-9001"], 4, ["a"], "", [])
        self.assertEqual(row["jira_url"], "https://issues.apache.org/jira/browse/FINERACT-9001")
        self.assertTrue({"ticket_key", "summary", "description", "jira_url", "open_prs"} <= set(row))


class MineReviewsTest(unittest.TestCase):
    PR = {"number": 42, "user": {"login": "author"}}

    def comment(self, login, body, **extra):
        return dict({"user": {"login": login}, "body": body, "html_url": f"https://example.invalid/{login}"}, **extra)

    def test_extract_skips_bots_author_and_trivial_notes(self):
        raw = {
            "review_comments": [self.comment("reviewer1", "Please use {} placeholders in this LOG.info call.",
                                             path="A.java"),
                                self.comment("coderabbitai[bot]", "Consider adding a test for this branch."),
                                self.comment("author", "Fixed the logging as you asked, thanks a lot.")],
            "reviews": [self.comment("reviewer2", "LGTM"), self.comment("reviewer2", "Can you add a unit test for the "
                                                                                     "rounding of BigDecimal here?")],
            "issue_comments": [self.comment("sonarqubecloud", "Quality Gate passed for this pull request.")],
        }
        comments = mine.extract_comments(self.PR, raw)
        self.assertEqual([c["reviewer"] for c in comments], ["reviewer1", "reviewer2"])
        self.assertEqual(comments[0]["themes"], ["logging"])
        self.assertEqual(set(comments[1]["themes"]), {"tests", "money-and-rounding"})

    def test_aggregate_thresholds_and_examples(self):
        def c(pr, reviewer, themes):
            return {"pr": pr, "reviewer": reviewer, "url": f"u{pr}", "body": "x" * 30, "themes": themes}

        rows = {r["theme"]: r for r in mine.aggregate([
            c(1, "reviewer-one", ["money-and-rounding"]), c(1, "reviewer-one", ["money-and-rounding"]),
            c(2, "reviewer-two", ["money-and-rounding"]), c(3, "reviewer-one", ["null-handling"]),
        ])}
        money = rows["money-and-rounding"]
        self.assertEqual((money["comments"], money["prs"], money["reviewers"]), (3, 2, 2))
        self.assertTrue(money["qualifies"])
        self.assertEqual(len(money["examples"]), 2)  # one example per pull request
        self.assertFalse(rows["null-handling"]["qualifies"])
        report = mine.to_markdown(list(rows.values()), "w", 3, 4)
        self.assertIn("| money-and-rounding | 2 | 2 | 3 | **nowhere** | yes |", report)
        self.assertNotIn("reviewer-one", report)  # reviewers are counted, never named


class BaselineTest(unittest.TestCase):
    def test_windows_cover_the_range_without_gaps(self):
        start, end = dt.date(2026, 10, 5), dt.date(2026, 12, 3)
        chunks = list(baseline_metrics.windows(start, end, 10))
        self.assertEqual(chunks[0][0], start)
        self.assertEqual(chunks[-1][1], end)
        for (_, b), (c, _) in zip(chunks, chunks[1:]):
            self.assertEqual(c - b, dt.timedelta(days=1))

    def test_merge_stats(self):
        def pr(hours, assoc="CONTRIBUTOR"):
            created = dt.datetime(2026, 11, 1, tzinfo=dt.timezone.utc)
            merged = created + dt.timedelta(hours=hours)
            return {"created_at": created.isoformat(), "closed_at": merged.isoformat(),
                    "pull_request": {"merged_at": merged.isoformat()}, "author_association": assoc}

        stats = baseline_metrics.merge_stats([pr(10), pr(30), pr(200, "MEMBER")])
        self.assertEqual(stats["all"]["median_hours"], 30.0)
        self.assertAlmostEqual(stats["all"]["share_within_1_day"], 0.333, places=3)
        self.assertEqual(stats["by_association"]["MEMBER"]["count"], 1)
        self.assertEqual([b["count"] for b in stats["all"]["days_histogram"]], [1, 1, 0, 1, 0, 0, 0])

    def test_histogram_edges(self):
        counts = [b["count"] for b in baseline_metrics.histogram([0, 24, 24.1, 168, 168.1, 24 * 60, 24 * 61])]
        self.assertEqual(counts, [2, 1, 1, 1, 0, 1, 1])  # each bin includes its upper edge: 168 h is 3-7 days


class GitStatsTest(unittest.TestCase):
    """Who merges and who writes, read from git history, with every name withheld."""

    def git(self, repo, *args, name="Pat Person", email="pat@example.org"):
        env = {**os.environ, "GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": email, "GIT_COMMITTER_NAME": name,
               "GIT_COMMITTER_EMAIL": email, "GIT_AUTHOR_DATE": "2026-11-01T12:00:00Z",
               "GIT_COMMITTER_DATE": "2026-11-01T12:00:00Z"}
        subprocess.run(["git", "-C", repo, "-c", "commit.gpgsign=false", *args], check=True, capture_output=True,
                       env=env)

    def test_names_withheld_and_bots_counted_apart_from_people(self):
        with tempfile.TemporaryDirectory() as repo:
            self.git(repo, "init", "-q", "-b", "develop")
            self.git(repo, "commit", "-q", "--allow-empty", "-m", "FINERACT-1: Fix a thing\n\nAssisted-By: Claude")
            self.git(repo, "switch", "-q", "-c", "feature")
            self.git(repo, "commit", "-q", "--allow-empty", "-m", "Bump a library",
                     name="dependabot[bot]", email="49699333+dependabot[bot]@users.noreply.github.com")
            self.git(repo, "switch", "-q", "develop")
            self.git(repo, "merge", "-q", "--no-ff", "feature", "-m", "Merge pull request #1 from someone/feature",
                     name="Alice Maintainer", email="alice@example.org")
            stats = baseline_metrics.git_stats(repo, dt.date(2026, 10, 5), dt.date(2026, 12, 3))
        self.assertEqual(stats["merges_by_committer"], {"Committer A": 1})
        self.assertEqual(stats["top_merger_share"], 1.0)
        self.assertEqual(stats["non_merge_commits"], 2)
        self.assertEqual(stats["commit_authors"], {"people": 1, "bots": 1})
        self.assertEqual(stats["assisted_by_authors"], {"people": 1, "bots": 0})
        self.assertEqual(stats["assisted_by_tools"], {"claude": 1})
        self.assertEqual(stats["assisted_by_values"], {"claude": 1})
        written = json.dumps(stats)
        for name in ("Alice", "Pat Person", "dependabot"):
            self.assertNotIn(name, written)


    def test_exact_assisted_by_values_keep_the_model_and_version(self):
        with tempfile.TemporaryDirectory() as repo:
            self.git(repo, "init", "-q", "-b", "develop")
            for i, trailer in enumerate(["claude-opus-5-5", "Claude-Opus-5-5", "claude-sonnet-5-5", "GPT-5"]):
                self.git(repo, "commit", "-q", "--allow-empty", "-m", f"FINERACT-{i}: Fix\n\nAssisted-By: {trailer}")
            self.git(repo, "commit", "-q", "--allow-empty", "-m", "FINERACT-9: Fix without help")
            stats = baseline_metrics.git_stats(repo, dt.date(2026, 10, 5), dt.date(2026, 12, 3))
        self.assertEqual(stats["commits_with_assisted_by"], 4)
        self.assertEqual(stats["assisted_by_tools"], {"claude": 3, "gpt": 1})  # tools collapse versions
        self.assertEqual(stats["assisted_by_values"],  # exact values keep them, ignoring case
                         {"claude-opus-5-5": 2, "claude-sonnet-5-5": 1, "gpt-5": 1})


class ChartTest(unittest.TestCase):
    """The charts in docs/img are drawn from discovery/output/baseline.json, never typed in."""

    def test_every_chart_is_valid_svg_built_from_the_data(self):
        baseline = json.loads(draw_charts.BASELINE.read_text())
        merges = baseline["git"]["merges_by_committer"]
        self.assertTrue(all(re.fullmatch(r"Committer [A-Z]", k) for k in merges))  # names withheld in the data
        for name, draw in draw_charts.CHARTS.items():
            for theme in draw_charts.THEMES:
                root = ET.fromstring(draw(baseline, theme))
                self.assertEqual(root.get("role"), "img")
                desc = root.find("{http://www.w3.org/2000/svg}desc").text
                if name == "who-merges":
                    self.assertIn(f"Committer A: {max(merges.values())}", desc)
                if name == "wait-times":
                    self.assertIn(str(baseline["merged"]["count"]), draw(baseline, theme))
                if name == "ai-disclosure":
                    self.assertIn("Devin: 0", desc)

    def test_committed_charts_match_the_data(self):
        baseline = json.loads(draw_charts.BASELINE.read_text())
        for name, draw in draw_charts.CHARTS.items():
            self.assertEqual((draw_charts.OUT / f"{name}.svg").read_text(), draw(baseline, "light"),
                             f"docs/img/{name}.svg is stale: run python3 discovery/draw_charts.py")


if __name__ == "__main__":
    unittest.main()
