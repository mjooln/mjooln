# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[2] / "examples" / "end-to-end.sh"
BIN = Path(sys.executable).parent


@pytest.mark.skipif(
    shutil.which("bash") is None or not (BIN / "mjooln").exists(),
    reason="needs bash and the installed mjooln entry point",
)
def test_end_to_end_example():
    """The README's end-to-end example runs (B17). CI also runs it
    against the built wheel in a fresh environment."""
    env = {**os.environ, "PATH": f"{BIN}{os.pathsep}{os.environ['PATH']}"}
    result = subprocess.run(
        ["bash", str(SCRIPT)], env=env, capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
    assert result.stderr.rstrip().endswith("OK")
