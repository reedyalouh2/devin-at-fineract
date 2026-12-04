> **Illustration.** Made-up tickets and results, run through the real scripts to show what this file looks like. Nothing here happened. See [the examples](../../README.md).

# Review packet: FINERACT-9905

> **DRY RUN.** No Devin session ran. This only shows the packet's shape.

[JIRA](https://issues.apache.org/jira/browse/FINERACT-9905) · [Devin session](https://app.devin.ai/sessions/devin-example0002) · [branch on the fork](https://github.com/your-github-user/fineract/tree/devin/FINERACT-9905-charge-late-fee-once) · 6.9 ACUs

**Devin's outcome:** `ready_for_review` with high confidence

> The late-payment fee is now charged once instead of twice.

## Red flags (6)

Where Devin's claims and its evidence disagree. Resolve each one before you sign.

- No test failed before the fix, so nothing shows the bug existed and is now gone.
- Devin says high confidence without a test that failed first.
- No test was added. Fineract asks for one with every change.
- Devin reports no test it ran and saw pass.
- A test Devin ran failed: `./gradlew :fineract-charge:test`
- A one-commit pull request needs the commit's first line to equal the title.

## Claims and evidence

| Devin says | Evidence |
|---|---|
| Root cause: The fee job ran for both the instalment and the loan. | Read the diff |
| Reproduced: `manually` | Called the API and saw two fees. |
| `./gradlew :fineract-charge:test` → **fail** | Devin says ChargeCalculationTest was already failing. |
| Pre-review check: ran, not blocked | no warnings explained |

**Tests added:** none  
**Files changed:** `fineract-charge/src/main/java/org/apache/fineract/portfolio/charge/service/LateFeeJob.java`

## Before you sign

Run these in your own Fineract checkout (`origin` is the fork, `upstream` is apache/fineract). `$KIT` is where you cloned this kit.

- [ ] **Read every changed line.** You sign it, so you need to be able to explain it.
  ```bash
  git fetch origin devin/FINERACT-9905-charge-late-fee-once
  git diff upstream/develop...FETCH_HEAD
  ```
- [ ] **Make the commits yours.** This re-authors and signs them, keeps the `Assisted-By` trailer, and checks the JIRA status, signatures and title. It pushes nothing.
  ```bash
  "$KIT"/checks/prepare_submission.sh . devin/FINERACT-9905-charge-late-fee-once "FINERACT-9905: Charge the late-payment fee once"
  ```
- [ ] **Open the pull request yourself** with the description in `FINERACT-9905.pr.md`, ticking each box only if it's true.
- [ ] **Answer the reviewers yourself.** Devin doesn't comment on apache/fineract.
