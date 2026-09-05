# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""Interactive playground. Run with `make repl` to drop into an ipython
session with all mjooln classes already imported and a few sample objects
on hand."""

import mjooln as mj
from mjooln import *  # noqa: F403

a1 = Atom("sensor__temperature")
a2 = Atom("sensor__humidity")
a3 = Atom("user__admin__profile")

print(f"mjooln {mj.__version__} loaded")
print(f"  atoms: a1={a1}  a2={a2}  a3={a3}")
