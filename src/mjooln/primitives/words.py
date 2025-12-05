from mjooln.primitives.word import Word


class Words:
    """Mutable collection of Word objects"""

    def __init__(self, words: list[Word | tuple | str]):
        self._words = [Word(w) if isinstance(w, str) else w for w in words]

    def __str__(self):
        return "[" + ", ".join([str(w) for w in self._words]) + "]"

    def __repr__(self):
        return "[" + ", ".join([w.__repr__() for w in self._words]) + "]"

    def __len__(self):
        return len(self._words)

    def __iter__(self):
        return iter(self._words)

    def __getitem__(self, i: int | slice):
        return self._words[i]

    def __iadd__(self, other):
        if isinstance(other, str) or isinstance(other, Word):
            self._words.append(Word(other) if isinstance(other, str) else other)
        elif isinstance(other, Words):
            self._words += other._words
        else:
            raise TypeError(f"Invalid type {type(other)}")
        return self

    def append(self, word: str | Word):
        if isinstance(word, str):
            word = Word(word)
        self._words.append(word)

    def unique(self):
        """Return new Words with unique words only"""
        return Words(list(set(self._words)))

    @property
    def first(self):
        """Return first word or None if empty"""
        return self._words[0] if self._words else None

    @property
    def last(self):
        """Return last word or None if empty"""
        return self._words[-1] if self._words else None

    def copy(self):
        """Return a shallow copy of this Words collection"""
        return Words(self._words.copy())

    def filter(self,
               startswith: str | None = None,
               endswith: str | None = None,
               contains: str | None = None):
        res = self._words.copy()  # Start with a list copy

        if startswith:
            res = [x for x in res if x.startswith(startswith)]

        if endswith:
            res = [x for x in res if x.endswith(endswith)]

        if contains:
            res = [x for x in res if contains in x]

        return Words(res)  # Return new Words object
