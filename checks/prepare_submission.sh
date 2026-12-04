#!/usr/bin/env bash
# Make a branch Devin pushed ready to submit to apache/fineract, with you as author and signer.
#
#   checks/prepare_submission.sh <fineract-checkout> <devin-branch> [pull request title]
#
# Creates submit/<devin-branch> from origin/<devin-branch>, rebases it onto upstream/develop, makes you the
# author of every commit and signs it (keeping the Assisted-By trailer), then runs the pre-review check with
# the submit profile. It pushes nothing and opens nothing: that stays your decision.
set -euo pipefail

if [ $# -lt 2 ]; then
    sed -n '2,8p' "$0"
    exit 2
fi
repo="$1"
branch="$2"
title="${3:-}"
here="$(cd "$(dirname "$0")" && pwd)"

if [ -n "$(git -C "$repo" status --porcelain)" ]; then
    echo "Your Fineract checkout has uncommitted changes. Commit or stash them first." >&2
    exit 1
fi
# Check signing works before touching any branch (this writes one throwaway commit object, nothing else).
if ! git -C "$repo" commit-tree -S -m "signing check" "$(git -C "$repo" rev-parse 'HEAD^{tree}')" >/dev/null 2>&1; then
    echo "git can't sign commits here. Set up a signing key first (CONTRIBUTING.md > Signing Your Commits)," >&2
    echo "then check with: git commit-tree -S -m test 'HEAD^{tree}'" >&2
    exit 1
fi
git -C "$repo" fetch origin "$branch"
git -C "$repo" fetch upstream develop
git -C "$repo" switch -C "submit/$branch" "origin/$branch"
if ! git -C "$repo" rebase upstream/develop --exec 'git commit --amend --no-edit --reset-author -S --quiet'; then
    git -C "$repo" rebase --abort || true
    echo "The rebase onto upstream/develop stopped (a conflict or a signing error) and was undone." >&2
    echo "Rebase submit/$branch by hand, or ask Devin to rebase its branch, then run this again." >&2
    exit 1
fi

echo
git -C "$repo" log --format='%h %G? %an <%ae> | %s' upstream/develop..HEAD
echo
args=(--repo-dir "$repo" --base upstream/develop --profile submit)
[ -n "$title" ] && args+=(--title "$title")
if python3 "$here/pre_review_check.py" "${args[@]}"; then
    echo
    echo "Next, after one last look at the diff:"
    echo "  git -C $repo push origin HEAD"
    echo "  gh pr create --repo apache/fineract --base develop --head <your-github-user>:submit/$branch"
else
    echo
    echo "Fix what the check blocks before you push."
    exit 1
fi
