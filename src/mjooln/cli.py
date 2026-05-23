# Copyright 2020 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Command-line interface for mjooln. Available as ``mj`` and ``mjooln``."""

try:
    import click
except ImportError as e:
    raise ImportError(
        "CLI requires click. Install with: pip install mjooln[cli]"
    ) from e

from mjooln import __version__
from mjooln.filesystem import Folder
from mjooln.primitives import Way
from mjooln.trunk import Trunk


@click.group()
@click.version_option(__version__, prog_name="mjooln")
def cli() -> None:
    """Environmentally Friendly File Handling."""


# ---------------------------------------------------------------------------
# atom
# ---------------------------------------------------------------------------


@cli.group()
def atom() -> None:
    """Work with atoms."""


@atom.command("new")
@click.argument("way")
def atom_new(way: str) -> None:
    """Create and print a new atom for WAY."""
    from mjooln.atom import Atom

    click.echo(Atom(Way(way)))


# ---------------------------------------------------------------------------
# trunk
# ---------------------------------------------------------------------------


@cli.group()
def trunk() -> None:
    """Manage trunks."""


@trunk.command("list")
def trunk_list() -> None:
    """List all trunks registered in the home folder."""
    trunks = Trunk.search()
    if not trunks:
        click.echo("No trunks found.")
        return
    for t in trunks:
        click.echo(f"{t.strand}  →  {t.folder}")


@trunk.command("search")
@click.argument("path", default=".", required=False)
def trunk_search(path: str) -> None:
    """Search PATH for trunks (default: current directory)."""
    folder = Folder(path)
    trunks = Trunk.search(folder)
    if not trunks:
        click.echo(f"No trunks found under {folder}.")
        return
    for t in trunks:
        click.echo(f"{t.strand}  →  {t.folder}")


@trunk.command("create")
@click.argument("strand")
@click.option(
    "--folder",
    "-f",
    default=".",
    show_default=True,
    help="Parent folder for the trunk.",
)
@click.option(
    "--extension",
    "-e",
    default="json",
    show_default=True,
    help="Default file extension for leaves.",
)
def trunk_create(strand: str, folder: str, extension: str) -> None:
    """Create a new trunk named STRAND."""
    t = Trunk.create(strand, Folder(folder), extension)
    click.echo(f"Created trunk '{t.strand}' at {t.folder}")
