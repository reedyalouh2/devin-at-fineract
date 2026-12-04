import copy
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "harness"))
import config as cfg  # noqa: E402
import run_tickets  # noqa: E402
import score  # noqa: E402
import sync_primitives  # noqa: E402
from devin_client import DevinClient, DevinError, normalize_session  # noqa: E402
from fake_devin import FakeDevin, sample_result  # noqa: E402
from schema_check import schema_size_ok, validate  # noqa: E402

SCHEMA = json.loads((cfg.ROOT / "devin" / "schemas" / "ticket_result.schema.json").read_text())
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
    def record(self, ticket, acus, outcome=None, arm="deployed"):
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
