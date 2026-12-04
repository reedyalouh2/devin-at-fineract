#!/usr/bin/env bash
# Check that Devin's machine can do Fineract work before you take the snapshot.
# Usage: bash verify_machine.sh [path-to-fineract] [path-to-devin-at-fineract]
set -u

FINERACT="${1:-$HOME/repos/fineract}"
KIT="${2:-$HOME/repos/devin-at-fineract}"
failures=0

check() {  # check "label" command...
    local label="$1"; shift
    if output="$("$@" 2>&1)"; then
        printf 'OK    %s\n' "$label"
    else
        printf 'FAIL  %s\n      %s\n' "$label" "$(printf '%s' "$output" | tail -3 | tr '\n' ' ')"
        failures=$((failures + 1))
    fi
}

java_is_25() { java -version 2>&1 | grep -m1 ' version ' | grep -E -q '"25([."]|$)'; }
enough_memory() {
    local gb; gb=$(awk '/MemTotal/ {print int($2 / 1048576)}' /proc/meminfo)
    [ "$gb" -ge 15 ] || [ -f "$HOME/.gradle/gradle.properties" ] || {
        echo "${gb} GB RAM: lower -Xmx in ~/.gradle/gradle.properties (keep the --add-exports flags)"; return 1; }
}
has_upstream() { git -C "$FINERACT" remote get-url upstream | grep -q 'apache/fineract'; }
not_signing() {
    [ "$(git -C "$FINERACT" config --get commit.gpgsign || echo false)" != "true" ] || {
        echo "commit.gpgsign is true: commits fail or carry the wrong key. Run: git config --global commit.gpgsign false"
        return 1; }
}
compiles() { (cd "$FINERACT" && ./gradlew --console=plain -q :fineract-core:compileJava); }
check_runs() { python3 "$KIT/checks/pre_review_check.py" --help >/dev/null; }
skill_present() { [ -f "$KIT/.agents/skills/fineract-ticket-to-pr/SKILL.md" ] && \
                  [ -f "$KIT/.agents/skills/fineract-bug-reproduction/SKILL.md" ]; }

check "Fineract checkout at $FINERACT" test -f "$FINERACT/gradlew"
check "upstream remote points at apache/fineract" has_upstream
check "commit signing is off (the submitter signs)" not_signing
check "java is version 25" java_is_25
check "Docker daemon is reachable (needed to compile)" docker info
check "enough memory for Gradle" enough_memory
check "fineract-core compiles" compiles
check "deployment kit and both skills at $KIT" skill_present
check "pre-review check runs" check_runs

if [ "$failures" -eq 0 ]; then
    echo "Machine ready. Take the snapshot."
else
    echo "$failures check(s) failed. Fix them before taking the snapshot."
    exit 1
fi
