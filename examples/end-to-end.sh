#!/usr/bin/env bash
# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0
#
# End-to-end example: give a file an identity, store it, mention it in a
# note, find it again from the note and get back the same bytes. Every
# step is a separate `mjooln` process, so the store is reopened by name
# each time. Runs in an empty temporary folder with its own mjooln home;
# nothing outside it is touched.

set -euo pipefail

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
    echo "Usage: $0"
    echo "Runs the mjooln end-to-end example in a temporary folder."
    echo "Needs 'mjooln' on PATH (pip install mjooln). Exit 0 if it works."
    exit 0
fi

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export MJOOLN__HOME="$work/mjooln home"   # a clean registry for the example
cd "$work"

step() { printf '\n# %s\n' "$*" >&2; }

step "Make a store named 'reports'"
mjooln store create "$work/reports"

step "Generate an atom: time, way and a random space"
atom=$(mjooln atom new reports__weekly)
echo "$atom"

step "Store a file under the atom (copied in; the original stays)"
printf 'day,temp\nmon,4.5\ntue,5.1\n' > "weekly report.csv"
mjooln store add reports "weekly report.csv" --atom "$atom"

step "Mention the atom in a Markdown note"
cat > note.md <<NOTE
# Week 52

Temperatures are up. Data: [$atom].
NOTE
cat note.md

step "Later, from another process: find the atom in the note"
found=$(mjooln atom find note.md)
echo "$found"
[[ "$found" == "$atom" ]]

step "Get the file back from the store, by name, into a new folder"
got=$(mjooln store get reports "$found" "$work/out/")
echo "$got"

step "Same bytes as the original"
cmp "weekly report.csv" "$got"
echo "OK" >&2
