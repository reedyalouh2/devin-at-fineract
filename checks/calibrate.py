"""Run the pre-review check over pull requests Fineract already merged, to find rules that misfire.

    python3 checks/calibrate.py --repo-dir ~/src/fineract --prs 40

A rule that blocks code the maintainers accepted is either wrong or stricter than the customer, and both
matter before Devin is held to it. The Assisted-By rule is left out by default: it applies to this deployment's
AI-assisted commits, not to every contributor's. Writes discovery/output/check_calibration.md.

What this measures: false alarms on code the maintainers accepted. It can't show what the check catches,
since every change here was accepted. It runs the agent profile, which leaves signatures and the ticket's
status to prepare_submission.sh, and it runs no Gradle task.
"""

import argparse
import collections
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pre_review_check as gate  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parents[1] / "discovery" / "output" / "check_calibration.md"


def merged_prs(repo, count):
    """(merge sha, '#1234', PR title) for the newest merged pull requests on the first-parent history."""
    out = subprocess.run(["git", "-C", str(repo), "log", "--first-parent", "--merges", f"-{count * 3}",
                          "--format=%H%x1f%s%x1f%b%x1e"], capture_output=True, text=True, check=True).stdout
    prs = []
    for record in out.split("\x1e"):
        record = record.strip()
        if record:
            sha, subject, body = record.split("\x1f", 2)
            if subject.startswith("Merge pull request #"):
                title = next((line for line in body.splitlines() if line.strip()), "")
                prs.append((sha, subject.split()[3], title))
    return prs[:count]


def first_version_of_legacy_rule(added, uses_dispatcher):
    """The legacy-command-api rule as I first wrote it: a warning on every new line that uses the older
    command style, in any file. Kept so the narrowing in checks/README.md can be checked."""
    return [gate.Finding("legacy-command-api", "warn", "", "AGENTS.md > Command processing", f"{a.path}:{a.line}")
            for a in added if gate.LEGACY_COMMAND_API.search(a.text)]


def count_rule(repo, prs, rule, check):
    """(warnings, pull requests warned) for one rule, with that rule's check swapped in."""
    original, gate.check_legacy_command_api = gate.check_legacy_command_api, check
    try:
        counts = [sum(f["rule"] == rule for f in gate.run_checks(repo, f"{sha}^1", f"{sha}^2", "agent",
                                                                  title=title)["findings"])
                  for sha, _, title in prs]
    finally:
        gate.check_legacy_command_api = original
    return sum(counts), sum(1 for c in counts if c)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--repo-dir", required=True)
    p.add_argument("--prs", type=int, default=40)
    p.add_argument("--ignore", nargs="*", default=["assisted-by"], help="rules to leave out (default: assisted-by)")
    args = p.parse_args(argv)

    blocks, warns, examples, blocked = collections.Counter(), collections.Counter(), {}, set()
    prs = merged_prs(args.repo_dir, args.prs)
    for sha, number, title in prs:
        report = gate.run_checks(args.repo_dir, f"{sha}^1", f"{sha}^2", "agent", title=title)
        for f in report["findings"]:
            if f["rule"] in args.ignore:
                continue
            if f["level"] == "block":
                blocks[f["rule"]] += 1
                blocked.add(number)
                examples.setdefault(f["rule"], f"{number} {f['where']}")
            elif f["level"] == "warn":
                warns[f["rule"]] += 1
                examples.setdefault(f["rule"], f"{number} {f['where']}".strip())

    head = subprocess.run(["git", "-C", args.repo_dir, "rev-parse", "--short", "HEAD"], capture_output=True,
                          text=True).stdout.strip()
    lines = [f"# Pre-review check against merged pull requests", "",
             f"_{len(prs)} most recent merged pull requests on Fineract `develop` at {head}, agent profile, "
             f"ignoring {', '.join(args.ignore) or 'nothing'}. From checks/calibrate.py._", "",
             f"**Blocked: {len(blocked)} of {len(prs)}.** A block here means a rule disagrees with the maintainers.", "",
             "| Rule | Level | Times | Example |", "|---|---|---|---|"]
    lines += [f"| {r} | block | {n} | {examples[r]} |" for r, n in blocks.most_common()]
    lines += [f"| {r} | warn | {n} | {examples[r]} |" for r, n in warns.most_common()]
    first, first_prs = count_rule(args.repo_dir, prs, "legacy-command-api", first_version_of_legacy_rule)
    lines += ["", f"The `legacy-command-api` rule as first written, a warning on every new line that uses the older "
              f"command style, raises **{first} warnings on {first_prs} of these {len(prs)} accepted changes**. "
              f"As narrowed to what `AGENTS.md` asks (production code in features that already use "
              f"`CommandDispatcher`), it raises {warns['legacy-command-api']}.", "",
              "This measures false alarms only: every change here was accepted, so it can't show what the check "
              "catches. It runs the agent profile, which leaves signatures and the ticket's status to "
              "`prepare_submission.sh`, and it runs no Gradle task."
              + (f" It leaves out {', '.join(f'`{r}`' for r in args.ignore)}"
                 + (", which applies only to AI-assisted commits." if args.ignore == ["assisted-by"] else ".")
                 if args.ignore else "")]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
