# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Command line interface: ``mjooln <noun> <verb> [arguments] [options]``.

A thin layer over the library: each verb is the Python method of the
same name. Results go to stdout, one per line (``--json``: one JSON
object per line); logs, warnings and errors go to stderr. Exit codes:
0 success, 1 failure, 2 usage error. Never interactive.
"""

import argparse
import json
import logging
import os
import sys
import uuid
from collections.abc import Iterable, Iterator, Sequence
from datetime import datetime, timezone
from typing import TextIO

import mjooln
from mjooln.core import Atom, MjoolnException, StoreError
from mjooln.filesystem import File, Folder
from mjooln.store import Store

_PROG = "mjooln"


class _Failed(Exception):
    """A command failed; the message is already printed. Exit 1."""


# ----------------------------------------------------------------------
# Output


def _atom_record(atom: Atom) -> dict:
    return {
        "atom": str(atom),
        "way": atom.way,
        "strands": atom.strands,
        "time": _iso(atom.time),
        "space": atom.space,
    }


def _iso(time: datetime) -> str:
    return (
        time.astimezone(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


def _out(args: argparse.Namespace, text: str, record: dict) -> None:
    """Print one result: *record* as JSON with ``--json``, else *text*."""
    if args.json:
        print(json.dumps(record, ensure_ascii=False))
    else:
        print(text)


def _err(message: str) -> None:
    print(f"{_PROG}: error: {message}", file=sys.stderr)


# ----------------------------------------------------------------------
# Argument helpers


def _store(ref: str) -> Store:
    """A store by path (contains a path separator or starts with ``~``
    or ``.``) or else by way."""
    if os.sep in ref or "/" in ref or ref.startswith(("~", ".")):
        return Store(os.path.expanduser(ref))
    store = Store.named(ref)
    if store is None:
        raise StoreError(
            f"No store named {ref!r}. Give a path, or create it with "
            f"'mjooln store create'."
        )
    return store


def _time(text: str) -> datetime:
    try:
        time = datetime.fromisoformat(text)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"not an ISO 8601 time: {text!r}"
        ) from None
    if time.tzinfo is None:
        raise argparse.ArgumentTypeError(
            f"time needs a timezone, e.g. {text}Z or {text}+01:00"
        )
    return time


def _space(text: str) -> str | uuid.UUID:
    """A UUID in any standard form, or a space as atoms write it."""
    try:
        return uuid.UUID(text)
    except ValueError:
        return text


def _lines(stream: TextIO) -> Iterator[str]:
    for line in stream:
        line = line.strip()
        if line:
            yield line


def _texts(files: Sequence[str]) -> Iterator[tuple[str, str]]:
    """(name, content) of each file; stdin for ``-`` or no files."""
    for name in files or ["-"]:
        if name == "-":
            yield "-", sys.stdin.read()
        else:
            with open(os.path.expanduser(name), encoding="utf-8") as f:
                yield name, f.read()


# ----------------------------------------------------------------------
# atom


def _atom_new(args: argparse.Namespace) -> None:
    atom = Atom(args.way, time=args.time, space=args.space)
    _out(args, str(atom), _atom_record(atom))


def _atom_parse(args: argparse.Namespace) -> None:
    texts: Iterable[str] = args.text or _lines(sys.stdin)
    failed = False
    for text in texts:
        try:
            atom = Atom.parse(text)
        except MjoolnException as e:
            _err(str(e))
            failed = True
            continue
        _out(
            args,
            f"{atom.way}\t{_iso(atom.time)}\t{atom.space}",
            _atom_record(atom),
        )
    if failed:
        raise _Failed


def _atom_find(args: argparse.Namespace) -> None:
    for name, text in _texts(args.file):
        for atom in Atom.find(text):
            record = _atom_record(atom)
            record["file"] = name
            _out(args, str(atom), record)


# ----------------------------------------------------------------------
# store


def _store_record(store: Store) -> dict:
    return {"way": store.way, "path": str(store.folder)}


def _file_record(file: File) -> dict:
    record = {"path": str(file)}
    atom = getattr(file, "atom", None)
    if atom is not None:
        record["atom"] = str(atom)
    return record


def _store_create(args: argparse.Namespace) -> None:
    folder = Folder(os.path.expanduser(args.folder))
    if not folder.exists():
        folder.create()
    store = Store.create(folder, way=args.way, depth=args.depth)
    _out(args, str(store.folder), _store_record(store))


def _store_search(args: argparse.Namespace) -> None:
    root = os.path.expanduser(args.root) if args.root else None
    for store in Store.search(root):
        _out(args, str(store.folder), _store_record(store))


def _store_add(args: argparse.Namespace) -> None:
    if args.atom is not None and len(args.file) > 1:
        raise _Usage("--atom takes one file; give one file per atom")
    store = _store(args.store)
    failed = False
    for name in args.file:
        try:
            stored = store.add(
                os.path.expanduser(name),
                atom=args.atom,
                move=args.move,
                overwrite=args.overwrite,
            )
        except MjoolnException as e:
            _err(str(e))
            failed = True
            continue
        _out(args, str(stored), _file_record(stored))
    if failed:
        raise _Failed


def _bound(text: str) -> Atom | datetime:
    """A range bound: a complete atom, or an ISO 8601 time with a
    timezone; a date alone (``2026-12-26``) means its start in UTC."""
    if Atom.matches(text):
        return Atom.parse(text)
    if len(text) == 10:
        try:
            return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    try:
        return _time(text)
    except argparse.ArgumentTypeError:
        raise argparse.ArgumentTypeError(
            f"not an atom, a date or an ISO 8601 time with a timezone: {text!r}"
        ) from None


def _store_list(args: argparse.Namespace) -> None:
    store = _store(args.store)
    atoms = store.between(args.start, args.end)
    for atom in atoms:
        _out(args, str(atom), _atom_record(atom))


def _store_path(args: argparse.Namespace) -> None:
    store = _store(args.store)
    found = store.path(
        args.atom, extension=args.extension, multiple=args.multiple
    )
    for file in found if isinstance(found, list) else [found]:
        _out(args, str(file), _file_record(file))


def _get_target(target: str | None, multiple: bool) -> File | Folder | None:
    """Like ``cp``: an existing folder, or a path ending in ``/``, is a
    folder to get into; any other path is the file to write. With
    *multiple* the target is always a folder."""
    if target is None:
        return None
    path = os.path.expanduser(target)
    if multiple or os.path.isdir(path) or target.endswith(("/", os.sep)):
        return Folder(path)
    return File(path)


def _store_get(args: argparse.Namespace) -> None:
    store = _store(args.store)
    got = store.get(
        args.atom,
        _get_target(args.target, args.multiple),
        extension=args.extension,
        move=args.move,
        multiple=args.multiple,
    )
    for file in got if isinstance(got, list) else [got]:
        _out(args, str(file), _file_record(file))


def _store_remove(args: argparse.Namespace) -> None:
    store = _store(args.store)
    store.remove(args.atom, extension=args.extension, multiple=args.multiple)


# ----------------------------------------------------------------------
# Parser


class _Usage(Exception):
    """A usage error found after parsing. Exit 2."""


def _parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--json",
        action="store_true",
        help="one JSON object per line instead of plain text",
    )

    parser = argparse.ArgumentParser(
        prog=_PROG,
        description="Atoms and file stores. Grammar: mjooln <noun> <verb>.",
        epilog="Exit codes: 0 success, 1 failure, 2 usage error.",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {mjooln.__version__}"
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="log details to stderr",
    )
    nouns = parser.add_subparsers(dest="noun", metavar="<noun>", required=True)

    # atom
    atom = nouns.add_parser("atom", help="make, check and find atoms")
    verbs = atom.add_subparsers(dest="verb", metavar="<verb>", required=True)

    p = verbs.add_parser("new", parents=[common], help="print a new atom")
    p.add_argument("way", help="the atom's way, e.g. notes__daily")
    p.add_argument(
        "--time",
        type=_time,
        help="ISO 8601 time with timezone (default: now)",
    )
    p.add_argument(
        "--space", type=_space, help="UUIDv4 (default: a random one)"
    )
    p.set_defaults(run=_atom_new)

    p = verbs.add_parser(
        "parse",
        parents=[common],
        help="check atoms and print their parts",
        description="Print way, time and space of each atom, tab "
        "separated. Exit 1 if any argument is not an atom.",
    )
    p.add_argument(
        "text", nargs="*", help="atom strings (default: lines from stdin)"
    )
    p.set_defaults(run=_atom_parse)

    p = verbs.add_parser(
        "find", parents=[common], help="find atoms in text files"
    )
    p.add_argument(
        "file", nargs="*", help="files to read; '-' or none reads stdin"
    )
    p.set_defaults(run=_atom_find)

    # store
    store = nouns.add_parser(
        "store", help="add files to and get them from stores"
    )
    verbs = store.add_subparsers(dest="verb", metavar="<verb>", required=True)
    ref = "a path (contains '/', or starts with '~' or '.') or a store's way"

    p = verbs.add_parser(
        "create", parents=[common], help="make a folder a store"
    )
    p.add_argument("folder", help="folder; created if missing")
    p.add_argument("--way", help="the store's name (default: folder name)")
    p.add_argument(
        "--depth",
        default="day",
        choices=("year", "month", "day", "hour", "minute", "second"),
        help="finest time folder level (default: day)",
    )
    p.set_defaults(run=_store_create)

    p = verbs.add_parser(
        "search", parents=[common], help="list the stores under a folder"
    )
    p.add_argument("root", nargs="?", help="folder (default: home)")
    p.set_defaults(run=_store_search)

    p = verbs.add_parser(
        "add",
        parents=[common],
        help="copy files into a store",
        description="Copy (or move) files into a store and print where "
        "they are stored. The atom is --atom, or else the file's stub. "
        "A file already stored with identical content is a retry: "
        "a warning, not an error.",
    )
    p.add_argument("store", help=ref)
    p.add_argument("file", nargs="+")
    p.add_argument("--atom", help="atom for the file (one file only)")
    p.add_argument("--move", action="store_true", help="move, not copy")
    p.add_argument(
        "--overwrite",
        action="store_true",
        help="replace a stored file with the same name",
    )
    p.set_defaults(run=_store_add)

    p = verbs.add_parser(
        "list",
        parents=[common],
        help="list a store's atoms in time order",
        description="List a store's atoms in time order, optionally only "
        "those with START <= atom < END. A bound is an atom or an ISO 8601 "
        "time with a timezone; a date alone (2026-12-26) means its start "
        "in UTC.",
    )
    p.add_argument("store", help=ref)
    p.add_argument(
        "--start", type=_bound, help="from this time or atom (included)"
    )
    p.add_argument(
        "--end", type=_bound, help="up to this time or atom (excluded)"
    )
    p.set_defaults(run=_store_list)

    p = verbs.add_parser(
        "path",
        parents=[common],
        help="print where a stored file is",
        description="Print the path of the file stored with an atom, "
        "without copying it. Treat it as read-only.",
    )
    p.add_argument("store", help=ref)
    p.add_argument("atom")
    p.add_argument(
        "--extension",
        help="pick the file with this extension ('' for none)",
    )
    p.add_argument(
        "--multiple",
        action="store_true",
        help="print every file stored with the atom",
    )
    p.set_defaults(run=_store_path)

    p = verbs.add_parser(
        "get",
        parents=[common],
        help="copy files out of a store",
        description="Copy (or move) the file stored with an atom out of "
        "the store, and print the new path. TARGET is a folder if it "
        "exists as one or ends with '/', else the file to write.",
    )
    p.add_argument("store", help=ref)
    p.add_argument("atom")
    p.add_argument("target", nargs="?", help="default: current folder")
    p.add_argument(
        "--extension",
        help="pick the file with this extension ('' for none)",
    )
    p.add_argument("--move", action="store_true", help="move, not copy")
    p.add_argument(
        "--multiple",
        action="store_true",
        help="get every file stored with the atom",
    )
    p.set_defaults(run=_store_get)

    p = verbs.add_parser(
        "remove", parents=[common], help="delete a stored file"
    )
    p.add_argument("store", help=ref)
    p.add_argument("atom")
    p.add_argument(
        "--extension",
        help="pick the file with this extension ('' for none)",
    )
    p.add_argument(
        "--multiple",
        action="store_true",
        help="delete every file stored with the atom",
    )
    p.set_defaults(run=_store_remove)

    return parser


class _Formatter(logging.Formatter):
    """Lowercase level names, like argparse's ``error:``."""

    def format(self, record: logging.LogRecord) -> str:
        record = logging.makeLogRecord(record.__dict__)
        record.levelname = record.levelname.lower()
        return super().format(record)


def _logging(verbose: bool) -> None:
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(_Formatter(f"{_PROG}: %(levelname)s: %(message)s"))
    logger = logging.getLogger("mjooln")
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG if verbose else logging.WARNING)


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return the exit code."""
    parser = _parser()
    args = parser.parse_args(argv)
    _logging(args.verbose)
    try:
        args.run(args)
    except _Usage as e:
        parser.error(str(e))  # exits 2
    except _Failed:
        return 1
    except BrokenPipeError:
        # Reader closed early (e.g. `| head`): stop quietly.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 1
    except (MjoolnException, OSError) as e:
        _err(str(e))
        return 1
    finally:
        logging.getLogger("mjooln").handlers.clear()
    return 0


if __name__ == "__main__":
    sys.exit(main())
