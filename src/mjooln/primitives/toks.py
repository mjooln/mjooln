# Copyright (c) 2020 Vemund Halmø Aarstrand
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, p    ublish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

from typing import Iterator, Callable
from .tok import Tok


class Toks:
    """Mutable collection of Tok objects
    
    Provides convenient methods for working with collections of toks,
    including filtering, searching, and manipulation.
    
    Examples:
        >>> toks = Toks(["user123", "admin", "test456"])
        >>> toks
        Toks(['user123', 'admin', 'test456'])
        
        >>> toks.append("newtok")
        >>> len(toks)
        4
        
        >>> toks.filter(lambda t: t.is_numeric)
        Toks(['123', '456'])
        
        >>> toks.first
        Tok('user123')
    """
    
    def __init__(self, toks=None):
        """Initialize Toks collection
        
        Args:
            toks: Iterable of Tok objects or strings to convert to Toks
        """
        self._toks: list[Tok] = []
        if toks:
            for tok in toks:
                self.append(tok)
    
    def __repr__(self):
        return f"Toks({[str(t) for t in self._toks]})"
    
    def __str__(self):
        return str([str(t) for t in self._toks])
    
    def __len__(self):
        return len(self._toks)
    
    def __iter__(self) -> Iterator[Tok]:
        return iter(self._toks)
    
    def __getitem__(self, index):
        return self._toks[index]
    
    def __contains__(self, item):
        tok = Tok(item) if not isinstance(item, Tok) else item
        return tok in self._toks
    
    def __eq__(self, other):
        if not isinstance(other, Toks):
            return False
        return self._toks == other._toks
    
    def append(self, tok: str | Tok):
        """Add a tok to the collection
        
        Args:
            tok: Tok or string to add
        """
        if not isinstance(tok, Tok):
            tok = Tok(tok)
        self._toks.append(tok)
    
    def extend(self, toks):
        """Add multiple toks to the collection
        
        Args:
            toks: Iterable of Toks or strings to add
        """
        for tok in toks:
            self.append(tok)
    
    def remove(self, tok: str | Tok):
        """Remove a tok from the collection
        
        Args:
            tok: Tok or string to remove
            
        Raises:
            ValueError: If tok not in collection
        """
        if not isinstance(tok, Tok):
            tok = Tok(tok)
        self._toks.remove(tok)
    
    def clear(self):
        """Remove all toks from the collection"""
        self._toks.clear()
    
    def filter(self, predicate: Callable[[Tok], bool]) -> 'Toks':
        """Filter toks by a predicate function
        
        Args:
            predicate: Function that takes a Tok and returns bool
            
        Returns:
            New Toks collection with filtered results
            
        Examples:
            >>> toks.filter(lambda t: t.is_numeric)
            >>> toks.filter(lambda t: len(t) > 5)
            >>> toks.filter(lambda t: t.startswith('user'))
        """
        return Toks([t for t in self._toks if predicate(t)])
    
    def map(self, func: Callable[[Tok], Tok]) -> 'Toks':
        """Apply a function to each tok
        
        Args:
            func: Function that takes a Tok and returns a Tok
            
        Returns:
            New Toks collection with mapped results
        """
        return Toks([func(t) for t in self._toks])
    
    def unique(self) -> 'Toks':
        """Get unique toks (removes duplicates, preserves order)
        
        Returns:
            New Toks collection with unique toks
        """
        seen = set()
        unique_toks = []
        for tok in self._toks:
            if tok not in seen:
                seen.add(tok)
                unique_toks.append(tok)
        return Toks(unique_toks)
    
    def sort(self, reverse: bool = False) -> 'Toks':
        """Sort toks alphabetically
        
        Args:
            reverse: If True, sort in descending order
            
        Returns:
            New sorted Toks collection
        """
        return Toks(sorted(self._toks, reverse=reverse))
    
    def join(self, separator: str = '') -> str:
        """Join all toks into a single string
        
        Args:
            separator: String to use between toks
            
        Returns:
            Joined string
        """
        return separator.join(str(t) for t in self._toks)
    
    @property
    def first(self) -> Tok | None:
        """Get the first tok, or None if empty"""
        return self._toks[0] if self._toks else None
    
    @property
    def last(self) -> Tok | None:
        """Get the last tok, or None if empty"""
        return self._toks[-1] if self._toks else None
    
    @property
    def is_empty(self) -> bool:
        """Check if collection is empty"""
        return len(self._toks) == 0
    
    def to_list(self) -> list[Tok]:
        """Convert to list of Toks"""
        return self._toks.copy()
    
    def to_strings(self) -> list[str]:
        """Convert to list of strings"""
        return [str(t) for t in self._toks]

    def to_word(self):
        """Convert to word"""
        from mjooln.primitives.word import Word
        return Word.from_toks(self._toks)


if __name__ == '__main__':
    toks = Toks(["asdf",'fdsd','dfdf'])

    print(3)