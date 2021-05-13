from mjooln.environment import *
from mjooln.exception import *
from mjooln.core import Doc
from mjooln.file import File


class DocFile(Doc):

    def __init__(self, file, **kwargs):
        self.__file = File.glass(file)
        super(DocFile, self).__init__(**kwargs)
