#!/usr/bin/env bash
# Create a GitHub pull request from the draft written by the execute-plan skill.
# Run where gh is logged in with access to the repository (or GH_TOKEN is set).
#
# Usage: scripts/create_mr.sh [-n|--dry-run] [-y|--yes] [-t|--target BRANCH] [DRAFT_FILE]
#
# Draft format: line 1 is "# <title>", line 2 is blank, the rest is the description.

set -euo pipefail

DRAFT=".mr-draft.md"
TARGET="main"
REMOTE="origin"
DRY_RUN=0
ASSUME_YES=0
MAX_TITLE=72

die() {
    echo "error: $*" >&2
    exit 1
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        -n | --dry-run) DRY_RUN=1 ;;
        -y | --yes) ASSUME_YES=1 ;;
        -t | --target)
            [[ $# -ge 2 ]] || die "$1 needs a branch name"
            TARGET="$2"
            shift
            ;;
        -h | --help)
            sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'
            exit 0
            ;;
        -*) die "unknown option: $1" ;;
        *) DRAFT="$1" ;;
    esac
    shift
done

cd "$(git rev-parse --show-toplevel 2>/dev/null)" || die "not inside a git repository"

# Draft
[[ -f "$DRAFT" ]] || die "draft not found: $DRAFT

The draft is written by the execute-plan skill when it finishes a plan
(run it in the devcontainer with Claude Code), or write it by hand:
line 1 '# <title>', line 2 blank, then the description in Markdown."
first_line="$(head -n 1 "$DRAFT" | tr -d '\r')"
[[ "$first_line" == "# "* ]] || die "line 1 of $DRAFT must be '# <title>'"
title="${first_line#\# }"
[[ -n "${title// /}" ]] || die "title is empty"
((${#title} <= MAX_TITLE)) || die "title is ${#title} characters, the limit is $MAX_TITLE"
[[ -z "$(sed -n '2p' "$DRAFT" | tr -d '\r[:space:]')" ]] || die "line 2 of $DRAFT must be blank"
body="$(tail -n +3 "$DRAFT" | tr -d '\r')"
[[ -n "${body//[[:space:]]/}" ]] || die "description is empty"

# Git state
branch="$(git branch --show-current)"
[[ -n "$branch" ]] || die "detached HEAD; check out the feature branch"
[[ "$branch" != "$TARGET" ]] || die "on the target branch ($TARGET); check out the feature branch"
[[ -z "$(git status --porcelain)" ]] || die "working tree is not clean; commit or stash first"

echo "Fetching $REMOTE/$TARGET..."
git fetch --quiet "$REMOTE" "$TARGET" || die "could not fetch $REMOTE/$TARGET"
git merge-base --is-ancestor "$REMOTE/$TARGET" HEAD ||
    die "$branch does not contain the latest $REMOTE/$TARGET; rebase or merge it first"

if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "--- dry run: nothing pushed or created ---"
    echo "Branch: $branch -> $TARGET"
    echo "Title:  $title"
    echo
    echo "$body"
    exit 0
fi

# gh
command -v gh >/dev/null 2>&1 || die "gh is not installed (https://cli.github.com)"
[[ -n "${GH_TOKEN:-}" ]] || gh auth status >/dev/null 2>&1 || die "gh is not logged in; run 'gh auth login'"
if gh pr view "$branch" --json state --jq 'select(.state == "OPEN") | .state' 2>/dev/null | grep -q OPEN; then
    die "an open pull request already exists for $branch"
fi

echo
echo "Branch: $branch -> $TARGET"
echo "Title:  $title"
echo
echo "$body"
echo
if [[ "$ASSUME_YES" -ne 1 ]]; then
    read -r -p "Push $branch and create this pull request? [y/N] " answer
    [[ "$answer" == [yY] || "$answer" == [yY][eE][sS] ]] || die "aborted"
fi

git push --set-upstream "$REMOTE" "$branch"
gh pr create \
    --head "$branch" \
    --base "$TARGET" \
    --title "$title" \
    --body "$body"

# Drafts are single-use; a stale one must not be reused for another branch
rm -f "$DRAFT"
echo "Removed $DRAFT"
