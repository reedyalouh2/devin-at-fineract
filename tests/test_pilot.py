import contextlib
import copy
import io
import json
import pathlib
import re
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pilot"))
import backlog_report  # noqa: E402
import config as cfg  # noqa: E402
import learn_from_reviews  # noqa: E402
import review_packet  # noqa: E402
import run_tickets  # noqa: E402
import score  # noqa: E402
import sync_primitives  # noqa: E402
from devin_client import DevinClient, DevinError, normalize_session  # noqa: E402
from fake_devin import FakeDevin, sample_reproduction, sample_result  # noqa: E402
from schema_check import schema_size_ok, validate  # noqa: E402

SCHEMA = json.loads((cfg.ROOT / "devin" / "schemas" / "ticket_result.schema.json").read_text())
REPRO_SCHEMA = json.loads((cfg.ROOT / "devin" / "schemas" / "reproduction_result.schema.json").read_text())
CONFIG = cfg.load(cfg.ROOT / "config.example.toml")
TICKETS = [{"ticket_key": f"FINERACT-99{i}", "summary": f"Summary {i}", "description": "Shows {braces}."}
           for i in range(1, 4)]


def client_for(fake, api="v3"):
    return DevinClient(api_key="test", api=api, org_id="org-test", transport=fake, sleep=lambda s: None)


class NormalizeTest(unittest.TestCase):
    def test_v1_and_v3_shapes_normalize_alike(self):
        v1 = normalize_session({"session_id": "devin-1", "status_enum": "blocked",
                                "pull_request": {"url": "https://github.com/u/fineract/pull/7"}})
        v3 = normalize_session({"devin_id": "devin-1", "status": "blocked", "acus_consumed": 4,
                                "pull_requests": [{"pr_url": "https://github.com/u/fineract/pull/7"}]})
        for s in (v1, v3):
            self.assertEqual(s["session_id"], "devin-1")
            self.assertTrue(s["stopped"])
            self.assertEqual(s["pull_requests"], ["https://github.com/u/fineract/pull/7"])
        self.assertIsNone(v1["acus_consumed"])
        self.assertEqual(v3["acus_consumed"], 4.0)
        self.assertFalse(normalize_session({"status": "working"})["stopped"])


class ClientTest(unittest.TestCase):
    def test_retries_rate_limits_then_raises_on_client_errors(self):
        calls = []

        def transport(method, url, headers, payload=None):
            calls.append(url)
            return (429, {"detail": "slow down"}) if len(calls) < 3 else (200, {"session_id": "devin-1"})

        self.assertEqual(client_for(transport).create_session("hi")["session_id"], "devin-1")
        self.assertEqual(len(calls), 3)
        with self.assertRaises(DevinError):
            client_for(lambda *a, **k: (422, {"detail": "bad"})).create_session("hi")

    def test_paths_per_api_version(self):
        fake = FakeDevin(api="v1")
        DevinClient(api_key="k", api="v1", transport=fake).create_session("FINERACT-1 hi")
        self.assertTrue(fake.requests[-1]["url"].endswith("/v1/sessions"))
        self.assertTrue(fake.requests[-1]["payload"]["idempotent"])
        fake = FakeDevin(api="v3")
        client_for(fake).create_session("FINERACT-1 hi")
        self.assertTrue(fake.requests[-1]["url"].endswith("/v3/organizations/org-test/sessions"))

    def test_key_required(self):
        with self.assertRaises(ValueError):
            DevinClient(api_key="", api="v1")


class SchemaTest(unittest.TestCase):
    def test_sample_result_is_valid_and_schema_fits(self):
        self.assertEqual(validate(sample_result("FINERACT-1", "devin/x"), SCHEMA), [])
        self.assertTrue(schema_size_ok(SCHEMA))

    def test_invalid_results_are_caught(self):
        bad = sample_result("FINERACT-1", "devin/x")
        bad["outcome"] = "done"
        bad["surprise"] = True
        del bad["tests"]
        errors = " ".join(validate(bad, SCHEMA))
        self.assertIn("outcome", errors)
        self.assertIn("surprise", errors)
        self.assertIn("tests", errors)
        self.assertTrue(validate({"ticket": "PROJ-1"}, SCHEMA))


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run_dir = pathlib.Path(self.tmp.name) / "run"
        self.logs = []

    def tearDown(self):
        self.tmp.cleanup()

    def runner(self, fake, arm, config=CONFIG):
        return run_tickets.Runner(client_for(fake), config, arm, self.run_dir, dry_run=True,
                                  sleep=lambda s: None, log=self.logs.append)

    def finished(self, records, arm):
        return [r for r in records.values() if r["arm"] == arm and r["event"] == "finished"]

    def test_deployed_arm_sends_schema_and_deployment_knowledge(self):
        fake = FakeDevin()
        records = self.runner(fake, "deployed").run(TICKETS, {"knowledge": {"a": "note-1", "b": "note-2"}})
        done = self.finished(records, "deployed")
        self.assertEqual(len(done), 3)
        self.assertTrue(all(r["structured_output_errors"] == [] for r in done))
        payload = fake.requests[0]["payload"]
        self.assertEqual(payload["knowledge_ids"], ["note-1", "note-2"])
        self.assertEqual(payload["max_acu_limit"], CONFIG["devin"]["max_acu_per_session"])
        self.assertIn("@skills:fineract-ticket-to-pr", payload["prompt"])
        self.assertIn("Shows {braces}.", payload["prompt"])

    def test_baseline_arm_gets_no_knowledge_and_no_schema(self):
        fake = FakeDevin()
        self.runner(fake, "baseline").run(TICKETS, {"knowledge": {"a": "note-1"}})
        payload = fake.requests[0]["payload"]
        self.assertEqual(payload["knowledge_ids"], [])
        self.assertNotIn("structured_output_schema", payload)
        self.assertNotIn("@skills", payload["prompt"])

    def test_budget_stops_new_sessions(self):
        config = copy.deepcopy(CONFIG)
        config["devin"].update(run_budget_acu=10, max_acu_per_session=8, max_concurrent=2)
        fake = FakeDevin()
        records = self.runner(fake, "deployed", config).run(TICKETS, {"knowledge": {"a": "n"}})
        self.assertEqual(len(self.finished(records, "deployed")), 1)
        self.assertTrue(any("budget" in line for line in self.logs))

    def test_resume_polls_started_sessions_instead_of_starting_again(self):
        fake = FakeDevin()
        first = self.runner(fake, "deployed")
        first.start(TICKETS[0], {"knowledge": {"a": "n"}})  # then the process "crashes"
        creates_before = sum(r["method"] == "POST" for r in fake.requests)
        records = self.runner(fake, "deployed").run(TICKETS[:1], {"knowledge": {"a": "n"}})
        self.assertEqual(sum(r["method"] == "POST" for r in fake.requests), creates_before)
        self.assertEqual(len(self.finished(records, "deployed")), 1)

    def test_rerun_skips_finished_tickets(self):
        fake = FakeDevin()
        self.runner(fake, "deployed").run(TICKETS, {"knowledge": {"a": "n"}})
        posts = sum(r["method"] == "POST" for r in fake.requests)
        self.runner(fake, "deployed").run(TICKETS, {"knowledge": {"a": "n"}})
        self.assertEqual(sum(r["method"] == "POST" for r in fake.requests), posts)

    def test_missing_deployment_knowledge_is_an_error(self):
        with self.assertRaises(SystemExit):
            self.runner(FakeDevin(), "deployed").run(TICKETS, {"knowledge": {}})


class ScoreTest(unittest.TestCase):
    @staticmethod
    def record(ticket, acus, outcome=None, arm="deployed"):
        return {"arm": arm, "ticket": ticket, "event": "finished", "acus_consumed": acus, "dry_run": False,
                "structured_output_requested": outcome is not None, "structured_output_errors": [],
                "structured_output": {"outcome": outcome, "friction": []} if outcome else None,
                "pull_requests": [] if outcome else ["https://github.com/u/fineract/pull/1"]}

    def test_cost_per_merged_pr_counts_failed_sessions(self):
        records = [self.record("FINERACT-1", 4.0, "ready_for_review"), self.record("FINERACT-2", 6.0, "needs_human")]
        reviews = {("deployed", "FINERACT-1"): {"gate_blocked": "no", "review_minutes": "10", "submitted": "yes",
                                                "merged": "yes"}}
        stats = score.arm_stats(records, reviews, usd_per_acu=2.0)
        self.assertEqual(stats["acus_total"], 10.0)
        self.assertEqual(stats["acus_per_merged_pr"], 10.0)
        self.assertEqual(stats["usd_per_merged_pr"], 20.0)
        self.assertEqual(stats["produced_change"], 1)
        self.assertEqual(stats["gate_passed"], (1, 1))

    def test_unknown_acus_leave_cost_out(self):
        records = [self.record("FINERACT-1", None, arm="baseline")]
        reviews = {("baseline", "FINERACT-1"): {"merged": "yes", "review_minutes": "30"}}
        stats = score.arm_stats(records, reviews, usd_per_acu=2.0)
        self.assertIsNone(stats["acus_per_merged_pr"])
        self.assertEqual(stats["human_minutes_per_merged_pr"], 30.0)
        self.assertIn("v1 API", score.to_markdown("r", {"baseline": stats}))


class BacklogTest(unittest.TestCase):
    """The backlog check: Devin tests whether each bug still happens, fixes nothing, and the report turns
    its verdicts into evidence for maintainers and a list of bugs worth fixing."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run_dir = pathlib.Path(self.tmp.name) / "backlog"

    def tearDown(self):
        self.tmp.cleanup()

    def run_backlog(self):
        fake = FakeDevin(fork_repo="u/fineract")
        runner = run_tickets.Runner(client_for(fake), CONFIG, cfg.BACKLOG_ARM, self.run_dir, dry_run=True,
                                    sleep=lambda s: None, log=lambda line: None)
        return fake, runner.run(TICKETS, {"knowledge": {"a": "note-1"}})

    def test_sample_reproductions_are_valid(self):
        for number in (3, 4, 5):  # one of each verdict the dry run produces
            self.assertEqual(validate(sample_reproduction(f"FINERACT-{number}"), REPRO_SCHEMA), [])
        self.assertTrue(schema_size_ok(REPRO_SCHEMA))
        self.assertTrue(validate(dict(sample_reproduction("FINERACT-3"), verdict="fixed"), REPRO_SCHEMA))

    def test_reproduce_arm_sends_its_own_skill_schema_and_cap(self):
        fake, records = self.run_backlog()
        payload = fake.requests[0]["payload"]
        self.assertEqual(payload["max_acu_limit"], CONFIG["arms"]["reproduce"]["max_acu_limit"])
        self.assertLess(payload["max_acu_limit"], CONFIG["devin"]["max_acu_per_session"])
        self.assertEqual(payload["structured_output_schema"]["title"], "Fineract reproduction result")
        self.assertIn("@skills:fineract-bug-reproduction", payload["prompt"])
        self.assertIn("Don't fix it.", payload["prompt"])
        done = [r for r in records.values() if r["event"] == "finished"]
        self.assertEqual(len(done), 3)
        self.assertTrue(all(r["structured_output_errors"] == [] for r in done))

    def test_report_and_fix_list(self):
        self.run_backlog()
        pairs = backlog_report.results(self.run_dir)
        verdicts = {record["ticket"]: output["verdict"] for record, output in pairs}
        self.assertEqual(verdicts, {"FINERACT-991": "not_reproduced", "FINERACT-992": "needs_info",
                                    "FINERACT-993": "reproduced"})
        report = backlog_report.to_markdown("backlog", pairs, "u/fineract")
        self.assertIn("DRY RUN", report)
        self.assertIn("https://github.com/u/fineract/tree/devin/repro/FINERACT-993", report)
        self.assertIn("Devin never posts", report)
        rows = backlog_report.fix_candidates(pairs, {t["ticket_key"]: t for t in TICKETS})
        self.assertEqual([(r["ticket_key"], r["summary"], r["repro_branch"]) for r in rows],
                         [("FINERACT-993", "Summary 3", "devin/repro/FINERACT-993")])

    def test_jira_comments_disclose_devin_and_skip_verdicts_a_person_must_judge(self):
        not_reproduced = sample_reproduction("FINERACT-4")
        not_reproduced["likely_fixed_by"] = {"commit": "abc1234", "reason": "It rounds before comparing."}
        comment = backlog_report.jira_comment(not_reproduced, "u/fineract")
        self.assertIn("https://github.com/apache/fineract/commit/abc1234: It rounds before comparing.", comment)
        self.assertIn("help from Devin", comment)
        self.assertIsNone(backlog_report.jira_comment(dict(not_reproduced, verdict="not_a_bug"), "u/fineract"))

    def test_scorecard_counts_backlog_cost_but_not_as_fix_attempts(self):
        self.run_backlog()
        by_arm, backlog = score.finished_by_arm(self.run_dir)
        self.assertEqual((by_arm, len(backlog)), ({}, 3))
        fix = ScoreTest.record("FINERACT-991", 4.0, "ready_for_review")
        reviews = {("deployed", "FINERACT-991"): {"merged": "yes"}}
        stats = score.arm_stats([fix], reviews, 0, backlog_acus=2.0)
        self.assertEqual((stats["sessions"], stats["acus_per_merged_pr"], stats["acus_backlog_check"]), (1, 6.0, 2.0))

    def test_fix_run_prompt_names_the_reproduction_branch(self):
        template = (cfg.ROOT / CONFIG["arms"]["deployed"]["prompt"]).read_text()
        ticket = dict(TICKETS[0], repro_branch="devin/repro/FINERACT-991")
        self.assertIn("devin/repro/FINERACT-991", run_tickets.build_prompt(template, ticket, CONFIG))
        self.assertIn("reproduce it yourself first", run_tickets.build_prompt(template, TICKETS[0], CONFIG))
        config = copy.deepcopy(CONFIG)
        config["fineract"]["assisted_by"] = "Devin-example-1.0"
        self.assertIn("Assisted-By: Devin-example-1.0", run_tickets.build_prompt(template, ticket, config))


def good_result(ticket="FINERACT-2690"):
    """A fix result whose claims and evidence agree, as a careful Devin session would report it."""
    title = f"{ticket}: Fix interest rounding on rescheduled loans"
    package = "org/apache/fineract/portfolio/loanaccount/rescheduleloan"
    return {
        "ticket": ticket, "outcome": "ready_for_review",
        "summary": "Rescheduled loans now round interest with the product's rounding mode.",
        "root_cause": "The reschedule path rounded with HALF_UP instead of the product's setting.",
        "branch": f"devin/{ticket}-interest-rounding", "proposed_pr_title": title,
        "commits": [{"sha": "abc1234", "subject": title}],
        "files_changed": [f"fineract-loan/src/main/java/{package}/RescheduleInterest.java",
                          f"fineract-loan/src/test/java/{package}/RescheduleInterestTest.java"],
        "reproduced": {"status": "failing_test_before_fix", "evidence": "expected: <10.01> but was: <10.00>"},
        "tests": {"added": ["RescheduleInterestTest#testFineract2690RoundsWithProductSetting"],
                  "ran": [{"command": "./gradlew :fineract-loan:test --tests RescheduleInterestTest",
                           "result": "pass"}]},
        "pre_review_check": {"ran": True, "blocked": False, "blocking_rules": [], "warnings_explained": []},
        "confidence": "high", "friction": [],
    }


class PacketTest(unittest.TestCase):
    """Review packets: Devin's claims next to the evidence, so the person who signs reviews quickly."""

    def test_consistent_result_has_no_red_flags_and_a_before_and_after_check(self):
        result = good_result()
        self.assertEqual(validate(result, SCHEMA), [])
        self.assertEqual(review_packet.red_flags(result), [])
        text, flags = review_packet.packet({"ticket": "FINERACT-2690", "url": "u"}, result, [], "u/fineract")
        self.assertEqual(flags, [])
        apply_line = next(line for line in text.splitlines() if "git apply -R" in line)
        self.assertIn("RescheduleInterest.java", apply_line)
        self.assertNotIn("RescheduleInterestTest.java", apply_line)  # the fix comes out, the test stays
        self.assertIn("./gradlew :fineract-loan:test --tests RescheduleInterestTest", text)

    def test_claims_without_evidence_are_flagged(self):
        result = good_result()
        result["reproduced"] = {"status": "no"}
        result["tests"]["ran"].append({"command": "./gradlew :fineract-loan:test", "result": "fail"})
        result["commits"][0]["subject"] = "Fix rounding"
        result["pre_review_check"]["ran"] = False
        flags = " ".join(review_packet.red_flags(result))
        for expected in ("No test failed before the fix", "high confidence", "A test Devin ran failed",
                         "commit's first line", "didn't run the pre-review check"):
            self.assertIn(expected, flags)

    def test_pr_description_uses_fineracts_template_and_leaves_the_boxes_to_the_submitter(self):
        text = review_packet.pr_description({"ticket": "FINERACT-2690"}, good_result())
        self.assertIn("https://issues.apache.org/jira/browse/FINERACT-2690", text)
        self.assertIn("I followed the [AI Policy]", text)
        self.assertEqual(text.count("- [ ]"), 8)
        self.assertNotIn("[x]", text)

    def test_queue_from_a_dry_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = pathlib.Path(tmp) / "run"
            run_tickets.Runner(client_for(FakeDevin()), CONFIG, "deployed", run_dir, dry_run=True,
                               sleep=lambda s: None, log=lambda line: None).run(TICKETS, {"knowledge": {"a": "n"}})
            with contextlib.redirect_stdout(io.StringIO()):
                review_packet.main([str(run_dir), "--config", str(cfg.ROOT / "config.example.toml")])
            self.assertIn("DRY RUN", (run_dir / "packets" / "README.md").read_text())
            self.assertTrue((run_dir / "packets" / "FINERACT-991.pr.md").read_text().startswith("<!-- DRY RUN"))


class FakeGitHub:
    def __init__(self, prs, raw):
        self.prs, self.raw, self.calls = prs, raw, []

    def get(self, path, params=None):
        self.calls.append(path)
        return self.prs[int(path.rsplit("/", 1)[1])], {}

    def paginate(self, path, params=None, max_pages=1000):
        self.calls.append(path)
        kind, number, sub = re.search(r"/(pulls|issues)/(\d+)/(comments|reviews)$", path).groups()
        key = {"pulls/comments": "review_comments", "pulls/reviews": "reviews", "issues/comments": "issue_comments"}
        return iter(self.raw[int(number)].get(key[f"{kind}/{sub}"], []))


class LearningTest(unittest.TestCase):
    """The learning loop: maintainers' comments on submitted pull requests become proposed lessons."""
    PR_URL = "https://github.com/apache/fineract/pull/7001"
    PRS = {7001: {"number": 7001, "user": {"login": "submitter"}, "merged_at": "2026-12-01T10:00:00Z"}}
    RAW = {7001: {
        "reviews": [
            {"user": {"login": "maintainer-a"}, "state": "CHANGES_REQUESTED", "html_url": PR_URL + "#review-1",
             "body": "Please keep the BigDecimal scale from the product's rounding mode instead of hardcoding 2."},
            {"user": {"login": "maintainer-b"}, "state": "APPROVED", "html_url": PR_URL + "#review-2", "body": "LGTM"}],
        "review_comments": [
            {"user": {"login": "maintainer-b"}, "path": "X.java", "html_url": PR_URL + "#discussion_r2",
             "body": "This log line should use a {} placeholder, not string concatenation."},
            {"user": {"login": "coderabbitai[bot]"}, "html_url": PR_URL + "#discussion_r3",
             "body": "Consider adding more tests for this method, please."}],
        "issue_comments": [
            {"user": {"login": "submitter"}, "html_url": PR_URL + "#issuecomment-4",
             "body": "Thanks, I updated the rounding as you suggested."}],
    }}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run_dir = pathlib.Path(self.tmp.name) / "pilot-1"
        self.run_dir.mkdir()
        (self.run_dir / "reviews.csv").write_text(
            "arm,ticket,gate_blocked,review_minutes,submitted,pr_url,merged,notes\n"
            f"deployed,FINERACT-2690,no,12,yes,{self.PR_URL},yes,\n"
            "deployed,FINERACT-2691,no,9,no,,no,\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_maintainer_comments_become_metrics_missed_rules_and_drafts(self):
        metrics, report = learn_from_reviews.learn(self.run_dir, FakeGitHub(self.PRS, self.RAW))
        self.assertEqual(metrics, {self.PR_URL: {"arm": "deployed", "ticket": "FINERACT-2690", "merged": True,
                                                 "maintainer_comments": 2, "changes_requested": 1}})
        missed, new = report.split("## New lessons")
        self.assertIn("### logging", missed)
        self.assertIn("### money-and-rounding", new)
        self.assertNotIn("Consider adding more tests", report)  # a bot
        self.assertNotIn("Thanks, I updated", report)  # the submitter

        draft = (self.run_dir / "knowledge-drafts" / "review-lesson-money-and-rounding.md").read_text()
        self.assertEqual(sync_primitives.parse_entry(draft)["status"], "draft")  # never uploaded as is
        ready = draft.replace("status: draft", "status: ready")
        self.assertEqual(sync_primitives.parse_entry(ready)["status"], "ready")

        learning = json.loads((self.run_dir / "learning.json").read_text())
        reviews = {("deployed", "FINERACT-2690"): {"pr_url": self.PR_URL, "merged": "yes"}}
        record = ScoreTest.record("FINERACT-2690", 5.0, "ready_for_review")
        stats = score.arm_stats([record], reviews, 0, learning)
        self.assertEqual((stats["maintainer_comments_median"], stats["changes_requested"]), (2, 1))

    def test_second_run_reads_the_cache(self):
        learn_from_reviews.learn(self.run_dir, FakeGitHub(self.PRS, self.RAW))
        offline = FakeGitHub({}, {})
        learn_from_reviews.learn(self.run_dir, offline)
        self.assertEqual(offline.calls, [])


class ExamplesTest(unittest.TestCase):
    """examples/ is built by examples/make_examples.py through the real scripts, and must stay in step with them."""

    def test_examples_are_current_and_labelled(self):
        sys.path.insert(0, str(cfg.ROOT / "examples"))
        import make_examples

        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp)
            built = make_examples.build(out)
            for relative in built:
                fresh = (out / relative).read_text()
                committed = cfg.ROOT / "examples" / relative
                self.assertTrue(committed.exists(), f"examples/{relative} is missing: run examples/make_examples.py")
                self.assertEqual(committed.read_text(), fresh,
                                 f"examples/{relative} is stale: run python3 examples/make_examples.py")
                if relative.suffix == ".md":
                    self.assertIn("**Illustration.**", fresh)


class SyncTest(unittest.TestCase):
    def test_real_entries_parse(self):
        entries = sync_primitives.load_entries()
        self.assertGreaterEqual(len(entries), 3)
        self.assertTrue(all(e["body"].strip() for e in entries))

    def test_plan(self):
        text = "---\nname: A\ntrigger_description: when\nstatus: ready\n---\nBody\n"
        draft = text.replace("name: A", "name: D").replace("ready", "draft")
        a, d = sync_primitives.parse_entry(text), sync_primitives.parse_entry(draft)
        b = sync_primitives.parse_entry(text.replace("name: A", "name: B"))
        existing = [{"id": "n1", "name": "A", "body": "Body\n", "trigger_description": "when"},
                    {"id": "n2", "name": "B", "body": "Old", "trigger_description": "when"}]
        actions = {e["name"]: action for action, e, _ in sync_primitives.plan([a, b, d], existing)}
        self.assertEqual(actions, {"A": "same", "B": "update", "D": "skip"})
        self.assertEqual(sync_primitives.plan([a], [])[0][0], "create")

    def test_bad_header(self):
        with self.assertRaises(ValueError):
            sync_primitives.parse_entry("---\nname: A\n---\nBody")


if __name__ == "__main__":
    unittest.main()
