import mjooln as mj
from mjooln import *
from mjooln.primitives import Word, Strand, Way, Atom, Zulu
from mjooln.trunk.trunk import DEFAULT_STRUCTURE, DEFAULT_EXTENSION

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
_TRUNK_PATH = Folder.temp()

def make_trunk(name="demo", structure=None, strand_count=None):
    """Create a fresh trunk in a temp folder. Deletes any existing one first."""
    path = _TRUNK_PATH / name
    if Trunk.is_trunk(path):
        import shutil; shutil.rmtree(str(path))
    return Trunk.create(path, name, structure=structure, strand_count=strand_count)

def demo_trunk():
    """Create a trunk, store a few atoms, and list what's inside."""
    t = make_trunk("demo")
    t.store(a1, '{"value": 21.5}')
    t.store(a2, '{"value": 55.1}')
    t.store(a3, '{"value": "active"}')
    print(t)
    print(f"  structure : {t.structure}")
    print(f"  a1 exists : {t.exists(a1)}")
    print(f"  a1 data   : {t.read(a1)}")
    files = t.since(Zulu(2000, 1, 1))
    print(f"  since 2000: {len(files)} file(s)")
    for f in files:
        print(f"    {f}")
    return t

print(f"mjooln {mj.__version__} loaded")
print(f"  ways : w1={w1}  w2={w2}  w3={w3}")
print(f"  atoms: a1, a2, a3")
print(f"  trunk helpers: make_trunk(), demo_trunk()")
