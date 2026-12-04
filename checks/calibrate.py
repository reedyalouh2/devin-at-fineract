"""Run the pre-review check over pull requests Fineract already merged, to find rules that misfire.

    python3 checks/calibrate.py --repo-dir ~/src/fineract --prs 40

A rule that blocks code the maintainers accepted is either wrong or stricter than the customer, and both
matter before Devin is held to it. The Assisted-By rule is left out by default: it applies to this deployment's
AI-assisted commits, not to every contributor's. Writes discovery/output/check_calibration.md.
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
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
