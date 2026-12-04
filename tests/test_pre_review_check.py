import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "checks"))
import pre_review_check as gate  # noqa: E402


def levels(findings, rule=None):
    return [f.level for f in findings if rule is None or f.rule == rule]


class TitleTest(unittest.TestCase):
    def test_good_title_passes(self):
        self.assertEqual(levels(gate.check_title("FINERACT-2690: Fix rounding in loan schedule")), ["pass"])

    def test_missing_jira_key_blocks(self):
        self.assertEqual(levels(gate.check_title("Fix rounding")), ["block"])
        self.assertEqual(levels(gate.check_title("FINERACT-2690 Fix rounding")), ["block"])  # no colon
        self.assertEqual(levels(gate.check_title(None)), ["block"])

    def test_style_warnings(self):
        for title in ("FINERACT-1: fix rounding", "FINERACT-1: Fixed rounding", "FINERACT-1: Fixing rounding"):
            self.assertIn("warn", levels(gate.check_title(title), "pr-title-style"), title)

    def test_verbs_that_only_look_past_tense(self):
        self.assertEqual(levels(gate.check_title("FINERACT-1: Embed the schedule generator"), "pr-title-style"), [])
        self.assertEqual(levels(gate.check_title("FINERACT-1: Add retry"), "pr-title-style"), [])


class CommitChecksTest(unittest.TestCase):
    def commit(self, message, signature="G", subject=None):
        return {"sha": "a" * 40, "signature": signature, "subject": subject or message.splitlines()[0],
                "message": message}

    def test_assisted_by_required(self):
        self.assertEqual(levels(gate.check_assisted_by([self.commit("FINERACT-1: Fix x")])), ["block"])
        ok = self.commit("FINERACT-1: Fix x\n\nBody.\n\nAssisted-By: Devin")
        self.assertEqual(levels(gate.check_assisted_by([ok])), ["pass"])
        lowercase = self.commit("FINERACT-1: Fix x\n\nassisted-by: Devin")
        self.assertEqual(levels(gate.check_assisted_by([lowercase])), ["pass"])

    def test_signatures_follow_ci_script(self):
        self.assertEqual(levels(gate.check_signatures([self.commit("x", "N")])), ["block"])
        self.assertEqual(levels(gate.check_signatures([self.commit("x", "G")])), ["pass"])
        self.assertEqual(levels(gate.check_signatures([self.commit("x", "E")])), ["pass"])  # signed, key not local
        self.assertEqual(levels(gate.check_signatures([self.commit("x", "B")])), ["warn"])

    def test_single_commit_subject_must_equal_title(self):
        c = self.commit("FINERACT-1: Fix x")
        self.assertEqual(gate.check_single_commit_title([c], "FINERACT-1: Fix x"), [])
        self.assertEqual(levels(gate.check_single_commit_title([c], "FINERACT-1: Fix y")), ["warn"])
        self.assertEqual(gate.check_single_commit_title([c, c], "FINERACT-1: Fix y"), [])


DIFF = """\
diff --git a/fineract-loan/src/main/java/org/apache/fineract/Foo.java b/fineract-loan/src/main/java/org/apache/fineract/Foo.java
index 1111111..2222222 100644
--- a/fineract-loan/src/main/java/org/apache/fineract/Foo.java
+++ b/fineract-loan/src/main/java/org/apache/fineract/Foo.java
@@ -10,0 +11,2 @@ class Foo {
+        System.out.println("debug");
+++counter;
@@ -40 +42 @@ class Foo {
-        LOG.info("x {}", y);
+        LOG.info("x " + y);
diff --git a/README.md b/README.md
--- a/README.md
+++ b/README.md
@@ -1,0 +2 @@
+System.out is fine in docs
"""


class DiffTest(unittest.TestCase):
    def test_parse_tracks_paths_and_line_numbers(self):
        added = gate.parse_unified_diff(DIFF)
        java = "fineract-loan/src/main/java/org/apache/fineract/Foo.java"
        self.assertEqual([(a.path, a.line) for a in added], [(java, 11), (java, 12), (java, 42), ("README.md", 2)])
        self.assertEqual(added[1].text, "++counter;")  # an added line that starts with "++" is not a header

    def test_line_rules(self):
        findings = gate.check_lines(gate.parse_unified_diff(DIFF), entity_files=set())
        rules = {(f.rule, f.where.rsplit(":", 1)[1]) for f in findings}
        self.assertIn(("no-system-out", "11"), rules)
        self.assertIn(("log-placeholders", "42"), rules)
        self.assertFalse(any(f.where.startswith("README.md") for f in findings))

    def lines(self, *texts, path="m/src/main/java/A.java"):
        return [gate.AddedLine(path, i + 1, t) for i, t in enumerate(texts)]

    def test_more_rules(self):
        cases = {
            "no-sneaky-throws": "    @SneakyThrows",
            "no-npe-catch": "    } catch (final NullPointerException e) {",
            "junit-expected": "    @Test(expected = IllegalStateException.class)",
            "use-slf4j": "    private static final Logger LOG = LoggerFactory.getLogger(A.class);",
            "no-log-trace": "        log.trace(\"x\");",
        }
        for rule, text in cases.items():
            self.assertIn(rule, {f.rule for f in gate.check_lines(self.lines(text), set())}, rule)

    def test_legacy_command_api_only_where_the_feature_migrated(self):
        path = "fineract-core/src/main/java/org/apache/fineract/portfolio/paymenttype/api/PaymentTypeApiResource.java"
        self.assertEqual(gate.feature_dir(path),
                         "fineract-core/src/main/java/org/apache/fineract/portfolio/paymenttype/")
        added = self.lines("    final CommandWrapper w = new CommandWrapperBuilder().build();",
                           "    final JsonCommand command = JsonCommand.from(json);", path=path)
        migrated = gate.check_legacy_command_api(added, lambda directory: True)
        self.assertEqual([(f.rule, f.where) for f in migrated], [("legacy-command-api", f"{path}:1")])  # once per file
        self.assertEqual(gate.check_legacy_command_api(added, lambda directory: False), [])
        test_path = path.replace("/src/main/", "/src/test/").replace(".java", "Test.java")
        self.assertEqual(gate.check_legacy_command_api(self.lines(added[1].text, path=test_path), lambda d: True), [])

    def test_empty_catch_on_one_or_two_lines(self):
        one = gate.check_lines(self.lines("    } catch (Exception e) {}"), set())
        two = gate.check_lines(self.lines("    } catch (Exception e) {", "    }"), set())
        handled = gate.check_lines(self.lines("    } catch (Exception e) {", "        throw e;", "    }"), set())
        self.assertIn("empty-catch", {f.rule for f in one})
        self.assertIn("empty-catch", {f.rule for f in two})
        self.assertNotIn("empty-catch", {f.rule for f in handled})

    def test_data_only_blocked_on_entities(self):
        added = self.lines("@Data", path="m/src/main/java/LoanEntity.java")
        self.assertIn("no-data-on-entity", {f.rule for f in gate.check_lines(added, {added[0].path})})
        self.assertNotIn("no-data-on-entity", {f.rule for f in gate.check_lines(added, set())})  # a DTO is fine


class ChangeShapeTest(unittest.TestCase):
    def test_tests_touched(self):
        main = "fineract-loan/src/main/java/A.java"
        self.assertEqual(levels(gate.check_tests_touched([main])), ["warn"])
        self.assertEqual(gate.check_tests_touched([main, "fineract-loan/src/test/java/ATest.java"]), [])
        self.assertEqual(gate.check_tests_touched([main, "integration-tests/src/test/java/LoanIT.java"]), [])

    def test_size(self):
        self.assertEqual(gate.check_size("10\t5\ta.java\n-\t-\timage.png\n"), [])
        self.assertEqual(levels(gate.check_size("900\t200\ta.java\n")), ["warn"])

    def test_liquibase(self):
        path = "fineract-provider/src/main/resources/db/changelog/tenant/parts/0200_x.xml"
        self.assertEqual(levels(gate.check_liquibase([path])), ["warn"])

    def test_gradle_never_runs_live_instance_suites(self):
        tasks = gate.gradle_tasks(["fineract-loan", "integration-tests"], with_tests=True)
        self.assertIn(":fineract-loan:test", tasks)
        self.assertIn(":integration-tests:checkstyleTest", tasks)
        self.assertNotIn(":integration-tests:test", tasks)

    def test_gradle_without_docker_runs_only_spotless(self):
        tasks = gate.gradle_tasks(["fineract-loan"], with_tests=True, compile=False)
        self.assertEqual(tasks, [":fineract-loan:spotlessCheck"])


class JiraTest(unittest.TestCase):
    def test_status(self):
        title = "FINERACT-2690: Fix x"
        self.assertEqual(levels(gate.check_jira_status(title, lambda key: "In Progress")), ["pass"])
        self.assertEqual(levels(gate.check_jira_status(title, lambda key: "Resolved")), ["block"])

        def unreachable(key):
            raise OSError("no route to host")

        self.assertEqual(levels(gate.check_jira_status(title, unreachable)), ["warn"])


def sh(repo, *args):
    return subprocess.run(["git", "-C", str(repo), "-c", "commit.gpgsign=false", "-c", "user.name=Dev",
                           "-c", "user.email=dev@example.invalid", *args],
                          check=True, capture_output=True, text=True).stdout


class EndToEndTest(unittest.TestCase):
    """Runs the whole check against a throwaway git repository."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = pathlib.Path(self.tmp.name)
        sh(self.repo, "init", "-q", "-b", "develop")
        src = self.repo / "fineract-loan/src/main/java/org/apache/fineract/Loan.java"
        src.parent.mkdir(parents=True)
        src.write_text("class Loan {\n}\n")
        sh(self.repo, "add", ".")
        sh(self.repo, "commit", "-q", "-m", "Initial")
        sh(self.repo, "switch", "-q", "-c", "feature")
        self.src = src

    def tearDown(self):
        self.tmp.cleanup()

    def commit_change(self, body, message):
        self.src.write_text(body)
        test = self.repo / "fineract-loan/src/test/java/org/apache/fineract/LoanTest.java"
        test.parent.mkdir(parents=True, exist_ok=True)
        test.write_text("class LoanTest {\n}\n")
        sh(self.repo, "add", ".")
        sh(self.repo, "commit", "-q", "-m", message)

    def test_violations_block(self):
        self.commit_change('class Loan {\n    void a() {\n        System.out.println("x");\n    }\n}\n',
                           "FINERACT-2690: Fix interest rounding")
        report = gate.run_checks(self.repo, "develop", "HEAD", "agent")
        self.assertTrue(report["blocked"])
        rules = {f["rule"] for f in report["findings"] if f["level"] == "block"}
        self.assertEqual(rules, {"assisted-by", "no-system-out"})

    def test_clean_change_is_ready_for_agent_but_unsigned_for_submit(self):
        self.commit_change("class Loan {\n    int a() {\n        return 1;\n    }\n}\n",
                           "FINERACT-2690: Fix interest rounding\n\nWhy it changed.\n\nAssisted-By: Devin")
        agent = gate.run_checks(self.repo, "develop", "HEAD", "agent")
        self.assertFalse(agent["blocked"], gate.render(agent))
        self.assertEqual(agent["title"], "FINERACT-2690: Fix interest rounding")

        submit = gate.run_checks(self.repo, "develop", "HEAD", "submit", jira_fetch=lambda key: "Open")
        self.assertTrue(submit["blocked"])
        self.assertEqual({f["rule"] for f in submit["findings"] if f["level"] == "block"}, {"signed-commits"})


if __name__ == "__main__":
    unittest.main()
