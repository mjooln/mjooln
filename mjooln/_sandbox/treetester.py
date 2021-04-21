from mjooln.file import Folder, File
from mjooln.trunk import Ground, Tree, Cave
import logging

logger = logging.getLogger('treetester')
logging.basicConfig(level=logging.DEBUG)

# Create test ground
fo = Folder.home().append('dev', 'data', 'treetester')
fo.touch()

Cave.delete('fleming', ignore_missing=True)
g = Ground.settle(fo, 'fleming')

Cave.delete('mirador', ignore_missing=True)

t = Tree.plant(g, 'mirador')

t.print()
