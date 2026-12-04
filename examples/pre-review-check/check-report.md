> **Illustration.** Made-up tickets and results, run through the real scripts to show what this file looks like. Nothing here happened, and links to tickets, sessions, branches and pull requests lead nowhere. See [the examples](../README.md).

# The pre-review check catching a made-up change

Devin's first attempt at FINERACT-9904, the late-payment fee charged twice, as the real check sees it. Devin runs the check before it hands anything over, so a person only ever sees the second version.

## First attempt: blocked 5 times

The commit message:

```text
Fix late fee
```

The change:

```diff
 .../org/apache/fineract/portfolio/charge/service/LateFeeJob.java  | 8 ++++++--
 1 file changed, 6 insertions(+), 2 deletions(-)

diff --git a/fineract-charge/src/main/java/org/apache/fineract/portfolio/charge/service/LateFeeJob.java b/fineract-charge/src/main/java/org/apache/fineract/portfolio/charge/service/LateFeeJob.java
index fdfda66..73bcfd2 100644
--- a/fineract-charge/src/main/java/org/apache/fineract/portfolio/charge/service/LateFeeJob.java
+++ b/fineract-charge/src/main/java/org/apache/fineract/portfolio/charge/service/LateFeeJob.java
@@ -12,8 +12,12 @@ public class LateFeeJob {
 
     public void run(List<Instalment> overdue) {
         for (Instalment instalment : overdue) {
-            charger.charge(instalment);
-            charger.charge(instalment.getLoan());
+            try {
+                charger.charge(instalment);
+            } catch (NullPointerException e) {
+                System.out.println("No loan for " + instalment.getId());
+            }
+            log.info("Charged the late fee for " + instalment.getId());
         }
     }
 }
```

What the check says, each rule with the file in Fineract it comes from:

```text
Pre-review check (agent): 'Fix late fee', 1 commit(s), 1 file(s)
  BLOCK pr-title: Title must start with 'FINERACT-<number>: ' (got: 'Fix late fee').  [.github/workflows/pr-title-check.yml]
  BLOCK assisted-by 942515ccc: Commit has no 'Assisted-By: TOOL-MODEL-VERSION' trailer disclosing AI use.  [CONTRIBUTING.md > AI Policy]
  BLOCK no-npe-catch fineract-charge/src/main/java/org/apache/fineract/portfolio/charge/service/LateFeeJob.java:17: Never catch NullPointerException.  [CONTRIBUTING.md > Error Handling]
  BLOCK no-system-out fineract-charge/src/main/java/org/apache/fineract/portfolio/charge/service/LateFeeJob.java:18: System.out, System.err and printStackTrace() are never allowed; use the @Slf4j logger.  [CONTRIBUTING.md > Logging]
  BLOCK log-placeholders fineract-charge/src/main/java/org/apache/fineract/portfolio/charge/service/LateFeeJob.java:20: Use {} placeholders in log messages, never string concatenation.  [CONTRIBUTING.md > Logging]
  WARN  tests-touched: Production code changed but no tests changed.  [CONTRIBUTING.md > Code Coverage]
Result: BLOCKED (5 blocking, 1 warning(s))
```

## After Devin fixed what it blocked

The commit message:

```text
FINERACT-9904: Charge the late-payment fee once

Assisted-By: Devin
```

The change:

```diff
 .../fineract/portfolio/charge/service/LateFeeJob.java    |  6 +++++-
 .../portfolio/charge/service/LateFeeJobTest.java         | 16 ++++++++++++++++
 2 files changed, 21 insertions(+), 1 deletion(-)

diff --git a/fineract-charge/src/main/java/org/apache/fineract/portfolio/charge/service/LateFeeJob.java b/fineract-charge/src/main/java/org/apache/fineract/portfolio/charge/service/LateFeeJob.java
index fdfda66..f804450 100644
--- a/fineract-charge/src/main/java/org/apache/fineract/portfolio/charge/service/LateFeeJob.java
+++ b/fineract-charge/src/main/java/org/apache/fineract/portfolio/charge/service/LateFeeJob.java
@@ -12,8 +12,12 @@ public class LateFeeJob {
 
     public void run(List<Instalment> overdue) {
         for (Instalment instalment : overdue) {
+            if (instalment.getLoan() == null) {
+                log.warn("Instalment {} has no loan, so no late fee was charged", instalment.getId());
+                continue;
+            }
             charger.charge(instalment);
-            charger.charge(instalment.getLoan());
+            log.info("Charged the late fee for instalment {}", instalment.getId());
         }
     }
 }
diff --git a/fineract-charge/src/test/java/org/apache/fineract/portfolio/charge/service/LateFeeJobTest.java b/fineract-charge/src/test/java/org/apache/fineract/portfolio/charge/service/LateFeeJobTest.java
new file mode 100644
index 0000000..0667b60
--- /dev/null
+++ b/fineract-charge/src/test/java/org/apache/fineract/portfolio/charge/service/LateFeeJobTest.java
@@ -0,0 +1,16 @@
+package org.apache.fineract.portfolio.charge.service;
+
+import static org.junit.jupiter.api.Assertions.assertEquals;
+
+import java.util.List;
+import org.junit.jupiter.api.Test;
+
+class LateFeeJobTest {
+
+    @Test
+    void testFineract9904ChargesTheLateFeeOnce() {
+        RecordingCharger charger = new RecordingCharger();
+        new LateFeeJob(charger).run(List.of(Instalment.overdueOn(new Loan())));
+        assertEquals(1, charger.charges());
+    }
+}
```

```text
Pre-review check (agent): 'FINERACT-9904: Charge the late-payment fee once', 1 commit(s), 2 file(s)
  PASS  pr-title: Title starts with a JIRA key.  [.github/workflows/pr-title-check.yml]
  PASS  assisted-by: Every commit discloses AI use.  [CONTRIBUTING.md > AI Policy]
Result: READY FOR REVIEW (0 blocking, 0 warning(s))
```

This runs in `agent` mode, as Devin does. When the person who signs runs it in `submit` mode, it also checks every commit's signature and that FINERACT-9904 is Open or In Progress in JIRA. With `--gradle --gradle-tests`, Devin's run also compiles the module, checks its style and runs its unit tests; this example skips that, since there is no real Fineract here to build.
