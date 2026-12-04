"""Pre-review check: catch what Fineract's CI and reviewers would reject, before a human sees it.

Every rule names its source (CONTRIBUTING.md, AGENTS.md or a CI workflow in apache/fineract),
so each one can be defended in a code review, or an interview.

Profiles:
  agent   Devin runs this before it reports a branch as ready. Skips commit signatures and
          the JIRA lookup, because the human submitter signs and checks those.
  submit  You run this right before pushing and opening the pull request. Everything.

    python3 checks/pre_review_check.py --repo-dir ~/src/fineract --profile agent
    python3 checks/pre_review_check.py --repo-dir ~/src/fineract --profile submit \\
        --title "FINERACT-1234: Fix rounding in loan schedule"

Exit code 1 if anything blocks, 0 otherwise. Add --json for machine-readable output and
--gradle to also run Spotless, Checkstyle and compilation for the modules you changed.
"""

import argparse
import dataclasses
import json
import pathlib
import re
import subprocess
import sys
import urllib.request

CONTRIB = "CONTRIBUTING.md"
TITLE_REGEX = re.compile(r"^(FINERACT-[0-9]+): ")  # .github/workflows/pr-title-check.yml
ALLOWED_JIRA_STATUSES = {"OPEN", "IN PROGRESS"}  # same workflow, "Verify Jira Story Status"
NOT_PAST_TENSE = {"embed", "seed", "feed", "need", "proceed", "exceed", "succeed", "shred", "speed"}
NOT_GERUND = {"bring", "string", "ping", "ring", "spring", "sing", "thing"}
PR_SIZE_WARN_LINES = 1000


@dataclasses.dataclass
class Finding:
    rule: str
    level: str  # "block", "warn" or "pass"
    message: str
    source: str
    where: str = ""


@dataclasses.dataclass
class AddedLine:
    path: str
    line: int
    text: str


# Rules applied to every added line of Java. (rule, level, pattern, message, source)
LINE_RULES = [
    ("no-system-out", "block", re.compile(r"\bSystem\.(out|err)\b|\.printStackTrace\("),
     "System.out, System.err and printStackTrace() are never allowed; use the @Slf4j logger.",
     f"{CONTRIB} > Logging"),
    ("log-placeholders", "block", re.compile(r"\b(log|LOG)\.(trace|debug|info|warn|error)\(\s*\"[^\"]*\"\s*\+"),
     "Use {} placeholders in log messages, never string concatenation.", f"{CONTRIB} > Logging"),
    ("no-log-trace", "warn", re.compile(r"\b(log|LOG)\.trace\("),
     "LOG.trace() is not used in Fineract.", f"{CONTRIB} > Logging"),
    ("no-sneaky-throws", "block", re.compile(r"@SneakyThrows\b"),
     "Never use @SneakyThrows; handle exceptions explicitly.", f"{CONTRIB} > Lombok"),
    ("no-npe-catch", "block", re.compile(r"catch\s*\(\s*(final\s+)?NullPointerException\b"),
     "Never catch NullPointerException.", f"{CONTRIB} > Error Handling"),
    ("empty-catch", "warn", re.compile(r"catch\s*\([^)]*\)\s*\{\s*\}"),
     "Empty catch block: rethrow or log with the root cause.", f"{CONTRIB} > Error Handling"),
    ("junit-expected", "block", re.compile(r"@Test\s*\(\s*expected\s*="),
     "Use assertThrows() instead of @Test(expected = ...).", f"{CONTRIB} > Error Handling"),
    ("no-new-disabled", "warn", re.compile(r"@Disabled\b"),
     "Don't disable tests inside a feature PR; flaky tests get their own small PR and JIRA.",
     f"{CONTRIB} > Flaky tests"),
    ("use-slf4j", "warn", re.compile(r"LoggerFactory\.getLogger\("),
     "Use Lombok's @Slf4j instead of declaring a logger by hand.", f"{CONTRIB} > Lombok"),
]

# The legacy command API is still the common style (AGENTS.md), so it only matters in production code of a
# feature whose write requests already go through CommandDispatcher. Calibrated on the 40 most recent merged
# pull requests: a warning on every new line that uses it gave 99 warnings on 11 of them, and this rule gives
# none. checks/calibrate.py recomputes both.
LEGACY_COMMAND_API = re.compile(r"\b(CommandWrapperBuilder|NewCommandSourceHandler|"
                                r"PortfolioCommandSourceWritePlatformService|FromJsonHelper|JsonCommand)\b|@CommandType\b")


def feature_dir(path):
    """The feature a file belongs to: two package levels below org/apache/fineract, e.g. .../portfolio/paymenttype/."""
    marker = "/org/apache/fineract/"
    if marker in path:
        head, _, rest = path.partition(marker)
        parts = rest.split("/")
        if len(parts) > 2:
            return f"{head}{marker}{parts[0]}/{parts[1]}/"
    return path.rsplit("/", 1)[0] + "/"


def check_legacy_command_api(added, uses_dispatcher):
    """uses_dispatcher(feature_dir) -> bool. One warning per file, only where the feature already migrated."""
    first_use = {}
    for a in added:
        production = a.path.endswith(".java") and "/src/main/" in a.path  # tests may mock legacy services
        if production and a.path not in first_use and LEGACY_COMMAND_API.search(a.text):
            first_use[a.path] = a.line
    return [Finding("legacy-command-api", "warn", "This feature already uses CommandDispatcher; don't add legacy "
                    "command handlers next to it. Use the typed command style.", "AGENTS.md > Command processing",
                    f"{path}:{line}")
            for path, line in first_use.items() if uses_dispatcher(feature_dir(path))]


def git(repo, *args, check=True):
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout


def read_commits(repo, rev_range):
    """Commits in the range, oldest first: sha, subject, full message, signature status (%G?)."""
    out = git(repo, "log", "--reverse", "--format=%H%x1f%G?%x1f%s%x1f%B%x1e", rev_range)
    commits = []
    for record in out.split("\x1e"):
        record = record.strip("\n")
        if record:
            sha, sig, subject, message = record.split("\x1f", 3)
            commits.append({"sha": sha, "signature": sig, "subject": subject, "message": message})
    return commits


def parse_unified_diff(diff_text):
    """Added lines (with their new line numbers) from `git diff --unified=0` output."""
    added, path, line_no, in_header = [], None, 0, False
    for raw in diff_text.splitlines():
        if raw.startswith("diff --git "):
            path, in_header = None, True
        elif in_header and raw.startswith("+++ "):
            target = raw[4:]
            path = None if target == "/dev/null" else target[2:] if target.startswith("b/") else target
        elif raw.startswith("@@"):
            in_header = False
            match = re.search(r"\+(\d+)", raw)
            line_no = int(match.group(1)) if match else 0
        elif not in_header and raw.startswith("+") and path:
            added.append(AddedLine(path, line_no, raw[1:]))
            line_no += 1
    return added


# ---- checks (pure functions, easy to unit test) -------------------------------------------

def check_title(title):
    if not title:
        return [Finding("pr-title", "block", "No pull request title given (use --title).",
                        ".github/workflows/pr-title-check.yml")]
    if not TITLE_REGEX.match(title):
        return [Finding("pr-title", "block", f"Title must start with 'FINERACT-<number>: ' (got: {title!r}).",
                        ".github/workflows/pr-title-check.yml")]
    findings = [Finding("pr-title", "pass", "Title starts with a JIRA key.", ".github/workflows/pr-title-check.yml")]
    words = TITLE_REGEX.sub("", title).split()
    first = words[0] if words else ""
    lowered = first.lower()
    looks_past = lowered.endswith("ed") and len(lowered) > 4 and lowered not in NOT_PAST_TENSE
    looks_gerund = lowered.endswith("ing") and len(lowered) > 5 and lowered not in NOT_GERUND
    if not first[:1].isupper() or looks_past or looks_gerund:
        findings.append(Finding("pr-title-style", "warn",
                                f"Start the description with an upper-case present-tense verb, "
                                f"like 'Fix' or 'Add' (got: {first!r}).", f"{CONTRIB} > Pull Requests"))
    return findings


def check_single_commit_title(commits, title):
    if len(commits) == 1 and title and commits[0]["subject"] != title:
        return [Finding("single-commit-title", "warn",
                        "A single-commit PR uses the PR title verbatim as the commit's first line.",
                        f"{CONTRIB} > Pull Requests", commits[0]["sha"][:9])]
    return []


def check_assisted_by(commits):
    missing = [c for c in commits if not re.search(r"(?im)^Assisted-By:\s*\S", c["message"])]
    if not commits:
        return []
    if missing:
        return [Finding("assisted-by", "block",
                        "Commit has no 'Assisted-By: TOOL-MODEL-VERSION' trailer disclosing AI use.",
                        f"{CONTRIB} > AI Policy", c["sha"][:9]) for c in missing]
    return [Finding("assisted-by", "pass", "Every commit discloses AI use.", f"{CONTRIB} > AI Policy")]


def check_signatures(commits):
    """Mirrors scripts/verify-signed-commits.sh --strict, which fails only on %G? == N (no signature)."""
    source = ".github/workflows/verify-commits.yml"
    findings = [Finding("signed-commits", "block", "Commit is not signed; CI will fail.", source, c["sha"][:9])
                for c in commits if c["signature"] == "N"]
    findings += [Finding("signed-commits", "warn", "Signature is bad or its key is revoked; CI only checks "
                         "that a signature exists, but GitHub won't show it as Verified.", source, c["sha"][:9])
                 for c in commits if c["signature"] in ("B", "R")]
    if not findings and commits:
        findings.append(Finding("signed-commits", "pass", "Every commit is signed.", source))
    return findings


EMPTY_CATCH_OPEN = re.compile(r"catch\s*\([^)]*\)\s*\{\s*$")
CLOSING_BRACE = re.compile(r"^\s*\}")


def check_lines(added, entity_files):
    findings = []
    for i, a in enumerate(added):
        if not a.path.endswith(".java"):
            continue
        for rule, level, pattern, message, source in LINE_RULES:
            if pattern.search(a.text):
                findings.append(Finding(rule, level, message, source, f"{a.path}:{a.line}"))
        # An empty catch block split over two lines: "catch (E e) {" then "}".
        following = added[i + 1] if i + 1 < len(added) else None
        if (EMPTY_CATCH_OPEN.search(a.text) and following and following.path == a.path
                and following.line == a.line + 1 and CLOSING_BRACE.match(following.text)):
            findings.append(Finding("empty-catch", "warn", "Empty catch block: rethrow or log with the root cause.",
                                    f"{CONTRIB} > Error Handling", f"{a.path}:{a.line}"))
        if a.path in entity_files and re.match(r"\s*@Data\b", a.text):
            findings.append(Finding("no-data-on-entity", "block",
                                    "Never put @Data on a JPA entity; use @Getter/@Setter/@NoArgsConstructor.",
                                    f"{CONTRIB} > Lombok", f"{a.path}:{a.line}"))
    return findings


# Test suites that drive a live Fineract instance over HTTP (CONTRIBUTING.md > Flaky tests).
LIVE_INSTANCE_MODULES = {"integration-tests", "twofactor-tests", "oauth2-tests", "oauth2-twofactor-tests",
                         "fineract-e2e-tests-core", "fineract-e2e-tests-runner"}


def check_tests_touched(changed_paths):
    main = [p for p in changed_paths if "/src/main/java/" in p]
    tests = [p for p in changed_paths if "/src/test/" in p or p.split("/", 1)[0] in LIVE_INSTANCE_MODULES]
    if main and not tests:
        return [Finding("tests-touched", "warn", "Production code changed but no tests changed.",
                        f"{CONTRIB} > Code Coverage")]
    return []


def check_size(numstat_text):
    total = 0
    for line in numstat_text.splitlines():
        added, deleted, _ = (line.split("\t", 2) + ["", ""])[:3]
        total += int(added) if added.isdigit() else 0
        total += int(deleted) if deleted.isdigit() else 0
    if total > PR_SIZE_WARN_LINES:
        return [Finding("pr-size", "warn", f"{total} lines changed. Fineract can't accept 'code dump' PRs; "
                        "split it or check the Pull Request Size Limit wiki page.", f"{CONTRIB} > Pull Requests")]
    return []


def check_liquibase(changed_paths):
    if any("/db/changelog/" in p for p in changed_paths):
        return [Finding("liquibase", "warn", "Database changelog changed: follow "
                        ".agents/skills/fineract-database/SKILL.md. CI will run its DDL-safety, changelog "
                        "registration and backward-compatibility checks.",
                        ".github/workflows/verify-liquibase-{ddl-safety,changelog-registration,"
                        "backward-compatibility}.yml")]
    return []


def check_jira_status(title, fetch=None):
    match = TITLE_REGEX.match(title or "")
    if not match:
        return []
    key = match.group(1)
    try:
        status = (fetch or fetch_jira_status)(key)
    except Exception as error:  # network, DNS, HTTP errors: report, don't crash the gate
        return [Finding("jira-status", "warn", f"Couldn't check {key} in JIRA ({error}).",
                        ".github/workflows/pr-title-check.yml")]
    if status.strip().upper() not in ALLOWED_JIRA_STATUSES:
        return [Finding("jira-status", "block", f"{key} has status {status!r}; CI requires Open or In Progress.",
                        ".github/workflows/pr-title-check.yml")]
    return [Finding("jira-status", "pass", f"{key} is {status}.", ".github/workflows/pr-title-check.yml")]


def fetch_jira_status(key):
    url = f"https://issues.apache.org/jira/rest/api/2/issue/{key}?fields=status"
    request = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "devin-at-fineract"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)["fields"]["status"]["name"]


def gradle_tasks(modules, with_tests, compile=True):
    """Style, compile (which also runs Error Prone) and, optionally, unit tests for each changed module.
    Suites that need a live Fineract instance are compiled and style-checked but never run here.
    With compile=False only Spotless runs: it is the one check that doesn't need the code to compile."""
    tasks = []
    for m in modules:
        tasks.append(f":{m}:spotlessCheck")
        if compile:
            tasks += [f":{m}:checkstyleMain", f":{m}:checkstyleTest", f":{m}:compileJava", f":{m}:compileTestJava"]
        if compile and with_tests and m not in LIVE_INSTANCE_MODULES:
            tasks.append(f":{m}:test")
    return tasks


def docker_available():
    try:
        return subprocess.run(["docker", "info"], capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def run_gradle(repo, changed_paths, with_tests, docker=None):
    modules = sorted({p.split("/", 1)[0] for p in changed_paths if "/" in p
                      and (pathlib.Path(repo) / p.split("/", 1)[0] / "build.gradle").exists()})
    if not modules:
        return []
    findings = []
    docker = docker_available() if docker is None else docker
    if not docker:
        # Since FINERACT-2069 (2026-11-11), :fineract-querydsl:querydslCodegen starts PostgreSQL in a
        # Testcontainers container, and fineract-core depends on it, so almost nothing compiles without Docker.
        findings.append(Finding("docker", "warn", "Docker isn't running, so only Spotless ran. Compiling Fineract "
                                "needs Docker: :fineract-querydsl:querydslCodegen starts PostgreSQL with "
                                "Testcontainers.", "fineract-querydsl-gradle-plugin (FINERACT-2069)"))
    tasks = gradle_tasks(modules, with_tests, compile=docker)
    result = subprocess.run(["./gradlew", "--no-daemon", "--console=plain", *tasks], cwd=repo,
                            capture_output=True, text=True)
    tail = "\n".join((result.stdout + result.stderr).strip().splitlines()[-15:])
    if result.returncode != 0:
        findings.append(Finding("gradle", "block", f"Gradle failed for {', '.join(modules)}. Try "
                                f"./gradlew spotlessApply for formatting.\n{tail}", f"{CONTRIB} > Checkstyle and Spotless"))
    else:
        findings.append(Finding("gradle", "pass", f"{' '.join(tasks)} passed.", f"{CONTRIB} > Checkstyle and Spotless"))
    return findings


# ---- driver -------------------------------------------------------------------------------

def run_checks(repo, base, head, profile, title=None, gradle=False, gradle_tests=False, jira_fetch=None):
    merge_base = git(repo, "merge-base", base, head).strip()
    rev_range = f"{merge_base}..{head}"
    commits = read_commits(repo, rev_range)
    if not title and commits:
        title = commits[0]["subject"]
    changed = [p for p in git(repo, "diff", "--name-only", rev_range).splitlines() if p]
    diff = git(repo, "diff", "--unified=0", "--no-color", "--no-ext-diff", rev_range, "--", "*.java")
    added = parse_unified_diff(diff)
    entity_files = {p for p in changed if p.endswith(".java")
                    and "@Entity" in git(repo, "show", f"{head}:{p}", check=False)}

    def uses_dispatcher(directory):
        return bool(git(repo, "grep", "-l", "-w", "CommandDispatcher", head, "--", directory, check=False).strip())

    findings = []
    findings += check_title(title)
    findings += check_single_commit_title(commits, title)
    findings += check_assisted_by(commits)
    findings += check_lines(added, entity_files)
    findings += check_legacy_command_api(added, uses_dispatcher)
    findings += check_tests_touched(changed)
    findings += check_size(git(repo, "diff", "--numstat", rev_range))
    findings += check_liquibase(changed)
    if profile == "submit":
        findings += check_signatures(commits)
        findings += check_jira_status(title, jira_fetch)
    if gradle:
        findings += run_gradle(repo, changed, gradle_tests)
    return {"title": title, "profile": profile, "commits": len(commits), "files": len(changed),
            "blocked": any(f.level == "block" for f in findings),
            "findings": [dataclasses.asdict(f) for f in findings]}


def render(report):
    icons = {"block": "BLOCK", "warn": "WARN ", "pass": "PASS "}
    order = {"block": 0, "warn": 1, "pass": 2}
    lines = [f"Pre-review check ({report['profile']}): {report['title']!r}, "
             f"{report['commits']} commit(s), {report['files']} file(s)"]
    for f in sorted(report["findings"], key=lambda f: order[f["level"]]):
        where = f" {f['where']}" if f["where"] else ""
        lines.append(f"  {icons[f['level']]} {f['rule']}{where}: {f['message']}  [{f['source']}]")
    blocks = sum(f["level"] == "block" for f in report["findings"])
    warns = sum(f["level"] == "warn" for f in report["findings"])
    lines.append(f"Result: {'BLOCKED' if report['blocked'] else 'READY FOR REVIEW'} "
                 f"({blocks} blocking, {warns} warning(s))")
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description="Catch what Fineract's CI and reviewers would reject.")
    p.add_argument("--repo-dir", default=".", help="your Fineract checkout")
    p.add_argument("--base", default="origin/develop", help="branch the PR targets (default: origin/develop)")
    p.add_argument("--head", default="HEAD")
    p.add_argument("--profile", choices=["agent", "submit"], default="agent")
    p.add_argument("--title", help="pull request title (default: first commit's subject)")
    p.add_argument("--gradle", action="store_true", help="also run Spotless, Checkstyle and compile")
    p.add_argument("--gradle-tests", action="store_true", help="with --gradle, also run unit tests")
    p.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = p.parse_args(argv)

    report = run_checks(args.repo_dir, args.base, args.head, args.profile, args.title,
                        args.gradle, args.gradle_tests)
    print(json.dumps(report, indent=2) if args.json else render(report))
    return 1 if report["blocked"] else 0


if __name__ == "__main__":
    sys.exit(main())
