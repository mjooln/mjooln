---
name: execute-plan
description: Execute an agreed implementation plan step by step, committing each step and drafting a merge request title and description at the end. Use when the user asks to execute, implement or carry out a plan, or to commit and prepare a merge request for finished work.
allowed-tools: Bash(git add *), Bash(git commit *), Bash(git fetch origin master), Bash(git merge-base *)
---

# Execute plan

Carries out an existing plan with small, verified commits. Committing is pre-approved only in this skill and in `pre-publish` (for its own fixes), so stay strictly inside the limits below. Harnesses that ignore `allowed-tools` will simply prompt for each commit; that is fine.

## Preconditions

Stop and ask the user if any of these fail:

- There is a plan: a file the user points to, or one agreed earlier in the conversation. Do not invent one.
- `git branch --show-current` is a feature branch, not `main` or `master`. Do not create or switch branches; ask the user to.
- `git status` shows a clean working tree, or the user confirms which existing changes belong to this work.
- The branch contains the latest `master`: run `git fetch origin master`, then `git merge-base --is-ancestor origin/master HEAD`. If it does not, ask the user to rebase or merge; do not do it yourself. If the fetch fails (for example no remote access in a container), say the check used the last fetched `origin/master` and ask whether to continue.

## Before starting

- Read `AGENTS.md` and the module README for each area the plan touches.
- If the plan touches an area with an entry in the `revisit` skill's watch list, read that entry. If one of its triggers is hit, report it and ask before continuing.
- If the plan touches `src/mjooln/encryption/`, read the `encryption-dev` skill.

## Loop, per plan step

1. Implement only that step. If the plan turns out to be wrong or incomplete, stop and ask. Do not improvise around it.
2. Add or update tests for the change.
3. Verify with `make test`, `make ci-lint`, `make ci-format` and `make typecheck` (use `make lint` and `make format` to fix). Never use `lft` or the `*-and-commit` targets; they commit on their own.
4. Update docs the step affects: the module README if the API changed, and `CHANGELOG.md` under `[Unreleased]` for user-visible changes.
5. Stage explicit file paths, then review `git diff --staged`. Do not stage anything unrelated to the step, secrets, or generated files.
6. Commit, one commit per logical step, with a short imperative message in the style of `git log`.

If verification fails, fix it before committing. After two failed attempts at the same problem, stop and report. Never commit a failing state.

## Hard limits

- Never push, amend, rebase, reset, force, tag, or use `--no-verify`.
- Never use `git add -A` or `git add .`.
- Do not change `.claude/settings.json`, other agent files or the `Makefile` as part of a plan unless the plan says so explicitly.
- Anything the plan does not cover goes in the report, not in a commit.

## Finish

1. Run the full verification once more on the final state, and repeat the `master` check. If `master` has moved on, report that a rebase or merge is needed before the merge request.
2. Write the merge request draft to `.mr-draft.md` in the repository root (gitignored; never commit it). Overwrite any existing draft, since it belongs to an earlier branch.
3. Report what was done per step, deviations from the plan, anything skipped, and follow-ups. Do not push; the user does that.

## Merge request draft

A script outside the development container, `scripts/create_mr.sh`, reads this file and creates the merge request, so the format is fixed. The script is run by the user, not by you. It validates the draft and the git state, then asks for confirmation before pushing and creating the merge request. It deletes the draft after the merge request is created.

- Line 1: `# <title>`, imperative, at most 72 characters, no trailing period.
- Line 2: blank.
- The rest is the description in Markdown, with these sections as relevant:
  - `## Summary`: what and why, in a few sentences.
  - `## Changes`: a short list, grouped by area.
  - `## Testing`: the commands actually run and their results. Do not claim anything that was not run.
  - `## Notes`: deviations from the plan, breaking changes, follow-ups, open questions.

Write plain Markdown with no secrets, no local paths and no instructions addressed to a reader or tool. The user reviews the draft before it is sent.
