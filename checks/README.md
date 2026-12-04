# Checks

Three tools that hold every change to Fineract's own rules: one Devin runs before handing anything over,
one tests those rules against the maintainers' own decisions, and one turns Devin's branch into a change a
person can sign and submit.

| File | What it does | Who runs it |
| --- | --- | --- |
| [`pre_review_check.py`](pre_review_check.py) | Reads only the lines a branch changes and checks them against Fineract's written rules. Every finding names the rule's source. | Devin, before it says a branch is ready. The person submitting, once more after signing. |
| [`calibrate.py`](calibrate.py) | Runs the check on changes the maintainers already accepted, to find rules that disagree with them | Me, whenever a rule changes |
| [`prepare_submission.sh`](prepare_submission.sh) | Makes the person submitting the author and signer of each commit, then runs the stricter checks. It pushes nothing. | The person submitting ([guide](../docs/guides/submitting-a-fix.md)) |

## The pre-review check

A finding either **blocks** or **warns**. It blocks only where Fineract's automated checks would fail, or
where `CONTRIBUTING.md` forbids something outright. Everything else warns, and Devin must explain each
warning it leaves in its report.

| Blocks when | In plain words | Source |
| --- | --- | --- |
| The title doesn't start with `FINERACT-<number>: ` | Every change must point to a ticket | `.github/workflows/pr-title-check.yml` |
| The ticket isn't Open or In Progress | Only for the person submitting, who can look it up | `.github/workflows/pr-title-check.yml` |
| A commit isn't signed | Only for the person submitting, who signs | `.github/workflows/verify-commits.yml` |
| A commit has no `Assisted-By` line | AI help must be disclosed | `CONTRIBUTING.md` > AI Policy |
| The changed modules don't compile, or fail the style checks | Checked only with `--gradle`, and Docker for compiling | `CONTRIBUTING.md` > Checkstyle and Spotless |
| Code prints to the console instead of logging, or builds log messages with `+` | House logging rules | `CONTRIBUTING.md` > Logging |
| Code uses `@SneakyThrows`, catches `NullPointerException`, or tests exceptions with `@Test(expected = ...)` | House error-handling rules | `CONTRIBUTING.md` > Lombok, Error Handling |
| A database entity uses Lombok's `@Data` | House rule for entities | `CONTRIBUTING.md` > Lombok |

It **warns** when production code changes without any test changing, a change is over 1,000 lines, a
database migration changes, a test is disabled, a title doesn't start with a verb like "Fix", a one-commit
change's title differs from its commit, an empty `catch` swallows an error, a logger is declared by hand
or `LOG.trace()` is used, or code in a feature that already uses Fineract's newer `CommandDispatcher` adds
the older command style (`AGENTS.md`).

It has two modes. **`agent`**, which Devin runs, skips signatures and the ticket's status, because the
person submitting handles both. **`submit`**, which that person runs, checks everything. If Apache's JIRA
can't be reached, the ticket-status rule only warns, so the person checks the status by hand.

## Tested against the maintainers' own decisions

A rule that blocks changes the maintainers accepted disagrees with them. So before holding Devin to the
check, I ran it on the 40 changes they had most recently accepted.

**It blocks none of them** ([`check_calibration.md`](../discovery/output/check_calibration.md)). It took
one correction. My first version of the rule about Fineract's older command style warned on every new line
that used it: 99 warnings on 11 of the 40 accepted changes. I narrowed it to what `AGENTS.md` actually asks,
production code in features that already use the newer style, and it raises none. `calibrate.py`
recomputes both numbers. Nine advisory warnings remain, and they match how the maintainers work: four large
changes, three one-commit changes whose title differs from the commit, one without test updates and one
database migration.

What this shows, and what it doesn't: the check raises no false alarms on work the maintainers accepted.
It can't show what the check catches, since all 40 were accepted. [An example](../examples/pre-review-check/check-report.md)
shows that on a made-up change: five blocks, each citing its source, and the corrected change passing. It ran in `agent` mode, so signatures and
the ticket's status weren't checked, and no Gradle task ran.

## Making a change yours: `prepare_submission.sh`

Run from a Fineract checkout, with Devin's branch and the title:

```bash
"$KIT"/checks/prepare_submission.sh . devin/FINERACT-1234-short-slug "FINERACT-1234: Fix the thing"
```

1. It checks that your checkout is clean and that your signing key works, before touching any branch.
2. It copies Devin's branch to `submit/<branch>` and brings it up to date with Fineract's latest code.
3. It makes you the author of each commit and signs it, keeping the `Assisted-By` line.
4. It runs the check in `submit` mode, which adds signatures and the ticket's status.
5. It prints the two commands to push and open the pull request, and runs neither: submitting stays your
   decision.

## Run them

```bash
python3 checks/pre_review_check.py --repo-dir ~/src/fineract --base upstream/develop --profile agent
```

```bash
python3 checks/calibrate.py --repo-dir ~/src/fineract --prs 40
```

Add `--gradle` to the check to compile the changed modules and run their style checks, and `--json` for
output a program can read. It exits with 1 when anything blocks.
