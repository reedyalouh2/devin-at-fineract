import datetime as dt
import io
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "discovery"))
import baseline_metrics  # noqa: E402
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
            c(1, "r1", ["money-and-rounding"]), c(1, "r1", ["money-and-rounding"]), c(2, "r2", ["money-and-rounding"]),
            c(3, "r1", ["null-handling"]),
        ])}
        money = rows["money-and-rounding"]
        self.assertEqual((money["comments"], money["prs"], money["reviewers"]), (3, 2, 2))
        self.assertTrue(money["qualifies"])
        self.assertEqual(len(money["examples"]), 2)  # one example per pull request
        self.assertFalse(rows["null-handling"]["qualifies"])
        report = mine.to_markdown(list(rows.values()), "w", 3, 4)
        self.assertIn("| money-and-rounding | 2 | 2 | 3 | **nowhere** | yes |", report)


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


if __name__ == "__main__":
    unittest.main()
