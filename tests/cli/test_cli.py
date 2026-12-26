# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import io
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

import pytest

from mjooln import Atom, Store
from mjooln.cli import main

A = Atom(
    "notes__daily",
    time=datetime(2026, 12, 23, 10, 0, tzinfo=timezone.utc),
    space="12345678_1234_4234_8234_123456789ABC",
)


def run(capsys, *argv, stdin=None, monkeypatch=None):
    """Run the CLI in process: (exit code, stdout lines, stderr)."""
    if stdin is not None:
        monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
    try:
        code = main([str(a) for a in argv])
    except SystemExit as e:
        code = e.code
    out, err = capsys.readouterr()
    return code, out.splitlines(), err


@pytest.fixture
def store(work):
    return Store.create(work / "my store", way="notes")


@pytest.fixture
def note(work):
    """A file named by atom A, in a folder with a space."""
    inbox = work / "in box"
    inbox.mkdir()
    path = inbox / f"{A}.md"
    path.write_text("hello")
    return path


# ----------------------------------------------------------------------
# Usage


class TestUsage:
    def test_no_arguments_is_usage_error(self, capsys):
        code, _, err = run(capsys)
        assert code == 2
        assert "usage" in err

    def test_unknown_verb(self, capsys):
        code, _, _ = run(capsys, "atom", "fly")
        assert code == 2

    def test_version(self, capsys):
        code, out, _ = run(capsys, "--version")
        assert code == 0
        assert out[0].startswith("mjooln ")


# ----------------------------------------------------------------------
# atom


class TestAtomNew:
    def test_new_prints_an_atom(self, capsys):
        code, out, err = run(capsys, "atom", "new", "notes__daily")
        assert code == 0
        assert err == ""
        assert len(out) == 1
        assert Atom.parse(out[0]).way == "notes__daily"

    def test_new_with_time_and_space(self, capsys):
        code, out, _ = run(
            capsys,
            "atom",
            "new",
            "notes__daily",
            "--time",
            "2026-12-23T11:00:00+01:00",
            "--space",
            "12345678-1234-4234-8234-123456789abc",
        )
        assert code == 0
        assert out == [str(A)]

    def test_new_json(self, capsys):
        code, out, _ = run(capsys, "atom", "new", "x", "--json")
        record = json.loads(out[0])
        assert record["way"] == "x"
        assert record["strands"] == ["x"]
        assert Atom.parse(record["atom"]).space == record["space"]
        assert record["time"].endswith("Z")

    def test_invalid_way_fails(self, capsys):
        code, out, err = run(capsys, "atom", "new", "Not_A_Way")
        assert code == 1
        assert out == []
        assert "Invalid way" in err

    def test_naive_time_is_usage_error(self, capsys):
        code, _, err = run(
            capsys, "atom", "new", "x", "--time", "2026-12-23T10:00:00"
        )
        assert code == 2
        assert "timezone" in err


class TestAtomParse:
    def test_valid(self, capsys):
        code, out, _ = run(capsys, "atom", "parse", A)
        assert code == 0
        assert out == [
            "notes__daily\t2026-12-23T10:00:00.000000Z\t"
            "12345678_1234_4234_8234_123456789ABC"
        ]

    def test_one_invalid_fails_but_prints_the_rest(self, capsys):
        code, out, err = run(capsys, "atom", "parse", "nope", A)
        assert code == 1
        assert len(out) == 1
        assert "nope" in err

    def test_reads_stdin(self, capsys, monkeypatch):
        code, out, _ = run(
            capsys,
            "atom",
            "parse",
            "--json",
            stdin=f"{A}\n\n{A}\n",
            monkeypatch=monkeypatch,
        )
        assert code == 0
        assert [json.loads(line)["atom"] for line in out] == [str(A)] * 2


class TestAtomFind:
    def test_find_in_files(self, capsys, work):
        doc = work / "a doc.md"
        doc.write_text(f"See [{A}] and {A}.\n")
        code, out, _ = run(capsys, "atom", "find", doc)
        assert code == 0
        assert out == [str(A), str(A)]

    def test_find_in_stdin(self, capsys, monkeypatch):
        code, out, _ = run(
            capsys,
            "atom",
            "find",
            "--json",
            stdin=f"x {A} y",
            monkeypatch=monkeypatch,
        )
        assert code == 0
        assert json.loads(out[0])["file"] == "-"

    def test_nothing_found_is_success(self, capsys, monkeypatch):
        code, out, _ = run(
            capsys, "atom", "find", "-", stdin="none", monkeypatch=monkeypatch
        )
        assert code == 0
        assert out == []

    def test_missing_file_fails(self, capsys, work):
        code, _, err = run(capsys, "atom", "find", work / "missing.md")
        assert code == 1
        assert "missing.md" in err


# ----------------------------------------------------------------------
# store


class TestStoreCreate:
    def test_create(self, capsys, work):
        code, out, _ = run(
            capsys, "store", "create", work / "new_store", "--depth", "month"
        )
        assert code == 0
        assert out == [str(work / "new_store")]
        store = Store(str(work / "new_store"))
        assert store.way == "new_store"
        assert store.config.depth == "month"

    def test_folder_name_not_a_way_needs_way(self, capsys, work):
        code, _, err = run(capsys, "store", "create", work / "new store")
        assert code == 1
        assert "way" in err.lower()

    def test_create_with_way(self, capsys, work):
        code, out, _ = run(
            capsys, "store", "create", work / "s", "--way", "notes", "--json"
        )
        assert code == 0
        assert json.loads(out[0])["way"] == "notes"
        assert Store.named("notes") is not None

    def test_create_twice_fails(self, capsys, store):
        code, _, err = run(capsys, "store", "create", store.folder)
        assert code == 1
        assert err.startswith("mjooln: error:")

    def test_bad_depth_is_usage_error(self, capsys, work):
        code, _, _ = run(
            capsys, "store", "create", work / "s", "--depth", "week"
        )
        assert code == 2


class TestStoreSearch:
    def test_search(self, capsys, store, work):
        code, out, _ = run(capsys, "store", "search", work, "--json")
        assert code == 0
        assert [json.loads(line)["way"] for line in out] == ["notes"]


class TestStoreAdd:
    def test_add_by_way(self, capsys, store, note):
        code, out, _ = run(capsys, "store", "add", "notes", note)
        assert code == 0
        assert out[0].endswith(f"{A}.md")
        assert os.path.isfile(out[0])
        assert note.exists()

    def test_add_by_path(self, capsys, store, note):
        code, _, _ = run(capsys, "store", "add", "./my store", note)
        assert code == 0
        assert store.exists(A)

    def test_add_with_atom_and_move(self, capsys, store, work):
        plain = work / "plain file.txt"
        plain.write_text("x")
        code, out, _ = run(
            capsys,
            "store",
            "add",
            "notes",
            plain,
            "--atom",
            A,
            "--move",
            "--json",
        )
        assert code == 0
        assert json.loads(out[0])["atom"] == str(A)
        assert not plain.exists()
        assert store.exists(A, "txt")

    def test_identical_retry_warns_and_succeeds(self, capsys, store, note):
        run(capsys, "store", "add", "notes", note)
        code, out, err = run(capsys, "store", "add", "notes", note)
        assert code == 0
        assert len(out) == 1
        assert "identical content" in err

    def test_different_content_fails_and_overwrite_replaces(
        self, capsys, store, note
    ):
        run(capsys, "store", "add", "notes", note)
        note.write_text("changed")
        code, out, err = run(capsys, "store", "add", "notes", note)
        assert code == 1
        assert out == []
        assert "different content" in err
        code, out, _ = run(capsys, "store", "add", "notes", note, "--overwrite")
        assert code == 0
        assert open(out[0]).read() == "changed"

    def test_one_bad_file_fails_but_adds_the_rest(
        self, capsys, store, note, work
    ):
        code, out, err = run(
            capsys, "store", "add", "notes", work / "missing", note
        )
        assert code == 1
        assert len(out) == 1
        assert store.exists(A)

    def test_atom_with_several_files_is_usage_error(self, capsys, store, note):
        code, _, _ = run(
            capsys, "store", "add", "notes", note, note, "--atom", A
        )
        assert code == 2

    def test_unknown_store_fails(self, capsys, note):
        code, _, err = run(capsys, "store", "add", "nosuch", note)
        assert code == 1
        assert "No store named" in err


class TestStoreList:
    def test_list_in_time_order(self, capsys, store, work):
        later = Atom("notes", time=datetime(2027, 1, 1, tzinfo=timezone.utc))
        for atom in (later, A):
            f = work / f"{atom}.txt"
            f.write_text(str(atom))
            store.add(str(f))
        code, out, _ = run(capsys, "store", "list", "notes")
        assert code == 0
        assert out == [str(A), str(later)]

    def test_empty_store(self, capsys, store):
        code, out, _ = run(capsys, "store", "list", "notes")
        assert code == 0
        assert out == []

    @pytest.fixture
    def three(self, store, work):
        atoms = [
            Atom("notes", time=datetime(2026, 12, d, 10, tzinfo=timezone.utc))
            for d in (24, 25, 26)
        ]
        for atom in atoms:
            f = work / f"{atom}.txt"
            f.write_text(str(atom))
            store.add(str(f))
        return atoms

    def test_start_and_end_dates(self, capsys, three):
        code, out, _ = run(
            capsys,
            "store",
            "list",
            "notes",
            "--start",
            "2026-12-25",
            "--end",
            "2026-12-26",
        )
        assert code == 0
        assert out == [str(three[1])]

    def test_time_and_atom_bounds(self, capsys, three):
        code, out, _ = run(
            capsys,
            "store",
            "list",
            "notes",
            "--start",
            "2026-12-25T10:00:00+00:00",
        )
        assert out == [str(three[1]), str(three[2])]
        code, out, _ = run(
            capsys, "store", "list", "notes", "--end", str(three[1])
        )
        assert out == [str(three[0])]

    def test_bad_bound_is_usage_error(self, capsys, three):
        code, _, err = run(
            capsys, "store", "list", "notes", "--start", "yesterday"
        )
        assert code == 2
        assert "--start" in err
        code, _, err = run(
            capsys, "store", "list", "notes", "--end", "2026-12-25T10:00"
        )
        assert code == 2


class TestStorePath:
    def test_prints_the_stored_path(self, capsys, store, note):
        store.add(str(note))
        code, out, _ = run(capsys, "store", "path", "notes", str(A))
        assert code == 0
        assert out == [str(store.path(A))]
        assert note.exists()  # add copied; path moved nothing

    def test_not_stored(self, capsys, store):
        code, _, err = run(capsys, "store", "path", "notes", str(A))
        assert code == 1
        assert "Not stored" in err


class TestStoreGet:
    @pytest.fixture
    def stored(self, store, note):
        store.add(str(note))
        return store

    def test_get_to_current_folder(self, capsys, stored, work):
        code, out, _ = run(capsys, "store", "get", "notes", A)
        assert code == 0
        assert out == [str(work / f"{A}.md")]

    def test_get_to_existing_folder(self, capsys, stored, work):
        (work / "out dir").mkdir()
        code, out, _ = run(capsys, "store", "get", "notes", A, work / "out dir")
        assert out == [str(work / "out dir" / f"{A}.md")]

    def test_get_to_new_folder_with_slash(self, capsys, stored, work):
        code, out, _ = run(capsys, "store", "get", "notes", A, "new dir/")
        assert code == 0
        assert out == [str(work / "new dir" / f"{A}.md")]

    def test_get_to_file_renames(self, capsys, stored, work):
        code, out, _ = run(capsys, "store", "get", "notes", A, "copy.md")
        assert code == 0
        assert out == [str(work / "copy.md")]
        assert (work / "copy.md").read_text() == "hello"

    def test_existing_target_fails(self, capsys, stored, work):
        (work / "copy.md").write_text("mine")
        code, _, _ = run(capsys, "store", "get", "notes", A, "copy.md")
        assert code == 1
        assert (work / "copy.md").read_text() == "mine"

    def test_get_move(self, capsys, stored):
        code, _, _ = run(capsys, "store", "get", "notes", A, "--move")
        assert code == 0
        assert not stored.exists(A)

    def test_several_files_need_multiple(self, capsys, stored, note):
        other = note.parent / f"{A}.json"
        other.write_text("{}")
        stored.add(str(other))
        code, _, err = run(capsys, "store", "get", "notes", A)
        assert code == 1
        assert "multiple" in err
        code, out, _ = run(
            capsys, "store", "get", "notes", A, "--extension", "json"
        )
        assert code == 0 and out[0].endswith(".json")
        code, out, _ = run(
            capsys, "store", "get", "notes", A, "all", "--multiple"
        )
        assert code == 0
        assert len(out) == 2
        assert all(os.path.basename(os.path.dirname(p)) == "all" for p in out)

    def test_missing_atom_fails(self, capsys, store):
        code, out, err = run(capsys, "store", "get", "notes", A)
        assert code == 1
        assert out == []
        assert "Not stored" in err

    def test_invalid_atom_fails(self, capsys, store):
        code, _, _ = run(capsys, "store", "get", "notes", "nope")
        assert code == 1


class TestStoreRemove:
    def test_remove(self, capsys, store, note):
        store.add(str(note))
        code, out, _ = run(capsys, "store", "remove", "notes", A)
        assert code == 0
        assert out == []
        assert not store.exists(A)

    def test_remove_missing_fails(self, capsys, store):
        code, _, _ = run(capsys, "store", "remove", "notes", A)
        assert code == 1

    def test_remove_several_needs_multiple(self, capsys, store, note):
        store.add(str(note))
        other = note.parent / f"{A}.json"
        other.write_text("{}")
        store.add(str(other))
        code, _, _ = run(capsys, "store", "remove", "notes", A)
        assert code == 1
        assert store.exists(A, "md") and store.exists(A, "json")
        code, _, _ = run(capsys, "store", "remove", "notes", A, "--multiple")
        assert code == 0
        assert not store.exists(A)


# ----------------------------------------------------------------------
# Real processes: entry point, pipes, another process reopening a store


def mjooln(*args, stdin=None):
    return subprocess.run(
        [sys.executable, "-m", "mjooln.cli", *map(str, args)],
        input=stdin,
        capture_output=True,
        text=True,
        check=False,
    )


class TestPipelines:
    def test_add_list_parse_get(self, work):
        assert (
            mjooln("store", "create", "my store", "--way", "notes").returncode
            == 0
        )
        atom = mjooln("atom", "new", "notes__daily").stdout.strip()
        (work / f"{atom}.md").write_text("hi")
        assert mjooln("store", "add", "notes", f"{atom}.md").returncode == 0

        listed = mjooln("store", "list", "notes")
        assert listed.stdout == f"{atom}\n"
        parsed = mjooln("atom", "parse", stdin=listed.stdout)
        assert parsed.returncode == 0
        assert parsed.stdout.startswith("notes__daily\t")

        found = mjooln("atom", "find", stdin=f"todo: see {atom}\n")
        got = mjooln("store", "get", "notes", found.stdout.strip(), "out/")
        assert got.returncode == 0
        assert (work / "out" / f"{atom}.md").read_text() == "hi"

    def test_errors_go_to_stderr(self, work):
        result = mjooln("store", "list", "nosuch")
        assert result.returncode == 1
        assert result.stdout == ""
        assert result.stderr.startswith("mjooln: error:")

    def test_closed_pipe_is_quiet(self, work):
        store = Store.create(str(work / "s"), way="many")
        for i in range(300):
            atom = Atom("many")
            f = work / f"{atom}.txt"
            f.write_text(str(i))
            store.add(str(f), move=True)
        result = subprocess.run(
            f"{sys.executable} -m mjooln.cli store list many | head -n 1",
            shell=True,
            capture_output=True,
            text=True,
        )
        assert len(result.stdout.splitlines()) == 1
        assert "Traceback" not in result.stderr
