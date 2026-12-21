# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Store paths from the shared spec fixtures (spec/atom.json)."""

import json
import os
from pathlib import Path

import pytest

from mjooln import Atom, AtomStore

CASES = json.loads(
    (Path(__file__).parents[2] / "spec" / "atom.json").read_text(
        encoding="utf-8"
    )
)["store_paths"]


@pytest.mark.parametrize(
    "case", CASES, ids=[f"{c['depth']}-{c['path']}" for c in CASES]
)
def test_store_path(root, src, case):
    store = AtomStore.make(root / f"store_{case['depth']}", depth=case["depth"])
    stored = store.add(src("a.txt", "x"), case["atom"])
    relative = os.path.relpath(stored, store.folder)
    assert Path(relative) == Path(case["path"]) / f"{case['atom']}.txt"
    assert store.get(Atom.parse(case["atom"]), root / "out").read() == "x"
