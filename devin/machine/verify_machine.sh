#!/usr/bin/env bash
# Check that Devin's machine can do Fineract work before you take the snapshot.
# Usage: bash verify_machine.sh [--build-only] [path-to-fineract] [path-to-devin-at-fineract]
#   --build-only  for plain Devin's snapshot: the machine must build Fineract, and this deployment's kit
#                 must not be on it, so the comparison measures only what the deployment adds.
set -u

BUILD_ONLY=false
if [ "${1:-}" = "--build-only" ]; then BUILD_ONLY=true; shift; fi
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
kit_absent() { [ ! -e "$KIT" ] || { echo "$KIT exists: remove it before plain Devin's snapshot"; return 1; }; }

check "Fineract checkout at $FINERACT" test -f "$FINERACT/gradlew"
check "upstream remote points at apache/fineract" has_upstream
check "commit signing is off (the submitter signs)" not_signing
check "java is version 25" java_is_25
check "Docker daemon is reachable (needed to compile)" docker info
check "enough memory for Gradle" enough_memory
check "fineract-core compiles" compiles
if $BUILD_ONLY; then
    check "deployment kit is not on the machine (plain Devin mustn't see it)" kit_absent
else
    check "deployment kit and both skills at $KIT" skill_present
    check "pre-review check runs" check_runs
fi

if [ "$failures" -eq 0 ]; then
    if $BUILD_ONLY; then echo "Machine ready for plain Devin. Take its snapshot."; else echo "Machine ready. Take the snapshot."; fi
else
    echo "$failures check(s) failed. Fix them before taking the snapshot."
    exit 1
fi
