from mjooln.core import Doc, JSON
from mjooln.atom import Zulu
from mjooln.file import File


class Document(Doc):

    @classmethod
    def load(cls, file):
        file = File.glass(file)
        doc_str = file.read()
        doc = JSON.loads(doc_str)
        doc['file'] = file
        return cls.from_doc(doc)

    def __init__(self, file, **kwargs):
        self.__file = File.glass(file)
        self.__created = None
        self.__modified = None
        super(Document, self).__init__(**kwargs)

    def __eq__(self, other):
        if isinstance(other, Document):
            return other.__file == self.__file \
                   and other.to_dict() == self.to_dict()
        return False

    def delete(self):
        self.__file.delete()

    def exists(self):
        return self.__file.exists()

    def modified(self):
        return self.__created

    def created(self):
        return self.__modified

    def to_doc(self):
        doc = super(Document, self).to_doc()
        doc['__created'] = self.__created.seed()
        doc['__modified'] = self.__modified.seed()
        return doc

    @classmethod
    def from_doc(cls, doc: dict):
        created = doc.pop('__created')
        modified = doc.pop('__modified')
        doc_file = cls(**doc)
        doc_file.__created = Zulu.from_seed(created)
        doc_file.__modified = Zulu.from_seed(modified)
        return doc_file

    def save(self):
        now = Zulu.now()
        if not self.exists():
            self.__created = now
        self.__modified = now
        doc_str = self.to_json()
        self.__file.write(doc_str)
