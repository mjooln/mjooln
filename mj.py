import logging

import mjooln as mj
from mjooln import *
from mjooln.primitives import Word, Strand, Way, Atom, Zulu
from mjooln.filesystem import Path, Folder, File
from mjooln.trunk import Trunk, Fiber
from mjooln.core import Toml

# Configure logging for debug output
logging.basicConfig(
    level=logging.DEBUG,
    format="%(name)s [%(levelname)s] %(message)s",
)

logging.getLogger("asyncio").setLevel(logging.INFO)
# ---------------------------------------------------------------------------
# Sample primitives
# ---------------------------------------------------------------------------
w1 = Way("sensor__temperature")
w2 = Way("sensor__humidity")
w3 = Way("user__admin__profile")

a1 = Atom(w1)
a2 = Atom(w2)
a3 = Atom(w3)

# ---------------------------------------------------------------------------
# Trunk helpers
# ---------------------------------------------------------------------------


print(f"mjooln {mj.__version__} loaded")
print(f"  ways : w1={w1}  w2={w2}  w3={w3}")
print(f"  atoms: a1, a2, a3")
