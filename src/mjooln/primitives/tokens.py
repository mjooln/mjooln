# Copyright (c) 2020 Vemund Halmø Aarstrand
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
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
from .token import Token


class Tokens:
    """Mutable collection of Token objects
    
    Provides convenient methods for working with collections of tokens,
    including filtering, searching, and manipulation.
    
    Examples:
        >>> tokens = Tokens(["user123", "admin", "test456"])
        >>> tokens
        Tokens(['user123', 'admin', 'test456'])
        
        >>> tokens.append("newtoken")
        >>> len(tokens)
        4
        
        >>> tokens.filter(lambda t: t.is_numeric)
        Tokens(['123', '456'])
        
        >>> tokens.first
        Token('user123')
    """
    
    def __init__(self, tokens=None):
        """Initialize Tokens collection
        
        Args:
            tokens: Iterable of Token objects or strings to convert to Tokens
        """
        self._tokens: list[Token] = []
        if tokens:
            for token in tokens:
                self.append(token)
    
    def __repr__(self):
        return f"Tokens({[str(t) for t in self._tokens]})"
    
    def __str__(self):
        return str([str(t) for t in self._tokens])
    
    def __len__(self):
        return len(self._tokens)
    
    def __iter__(self) -> Iterator[Token]:
        return iter(self._tokens)
    
    def __getitem__(self, index):
        return self._tokens[index]
    
    def __contains__(self, item):
        token = Token(item) if not isinstance(item, Token) else item
        return token in self._tokens
    
    def __eq__(self, other):
        if not isinstance(other, Tokens):
            return False
        return self._tokens == other._tokens
    
    def append(self, token: str | Token):
        """Add a token to the collection
        
        Args:
            token: Token or string to add
        """
        if not isinstance(token, Token):
            token = Token(token)
        self._tokens.append(token)
    
    def extend(self, tokens):
        """Add multiple tokens to the collection
        
        Args:
            tokens: Iterable of Tokens or strings to add
        """
        for token in tokens:
            self.append(token)
    
    def remove(self, token: str | Token):
        """Remove a token from the collection
        
        Args:
            token: Token or string to remove
            
        Raises:
            ValueError: If token not in collection
        """
        if not isinstance(token, Token):
            token = Token(token)
        self._tokens.remove(token)
    
    def clear(self):
        """Remove all tokens from the collection"""
        self._tokens.clear()
    
    def filter(self, predicate: Callable[[Token], bool]) -> 'Tokens':
        """Filter tokens by a predicate function
        
        Args:
            predicate: Function that takes a Token and returns bool
            
        Returns:
            New Tokens collection with filtered results
            
        Examples:
            >>> tokens.filter(lambda t: t.is_numeric)
            >>> tokens.filter(lambda t: len(t) > 5)
            >>> tokens.filter(lambda t: t.startswith('user'))
        """
        return Tokens([t for t in self._tokens if predicate(t)])
    
    def map(self, func: Callable[[Token], Token]) -> 'Tokens':
        """Apply a function to each token
        
        Args:
            func: Function that takes a Token and returns a Token
            
        Returns:
            New Tokens collection with mapped results
        """
        return Tokens([func(t) for t in self._tokens])
    
    def unique(self) -> 'Tokens':
        """Get unique tokens (removes duplicates, preserves order)
        
        Returns:
            New Tokens collection with unique tokens
        """
        seen = set()
        unique_tokens = []
        for token in self._tokens:
            if token not in seen:
                seen.add(token)
                unique_tokens.append(token)
        return Tokens(unique_tokens)
    
    def sort(self, reverse: bool = False) -> 'Tokens':
        """Sort tokens alphabetically
        
        Args:
            reverse: If True, sort in descending order
            
        Returns:
            New sorted Tokens collection
        """
        return Tokens(sorted(self._tokens, reverse=reverse))
    
    def join(self, separator: str = '') -> str:
        """Join all tokens into a single string
        
        Args:
            separator: String to use between tokens
            
        Returns:
            Joined string
        """
        return separator.join(str(t) for t in self._tokens)
    
    @property
    def first(self) -> Token | None:
        """Get the first token, or None if empty"""
        return self._tokens[0] if self._tokens else None
    
    @property
    def last(self) -> Token | None:
        """Get the last token, or None if empty"""
        return self._tokens[-1] if self._tokens else None
    
    @property
    def is_empty(self) -> bool:
        """Check if collection is empty"""
        return len(self._tokens) == 0
    
    def to_list(self) -> list[Token]:
        """Convert to list of Tokens"""
        return self._tokens.copy()
    
    def to_strings(self) -> list[str]:
        """Convert to list of strings"""
        return [str(t) for t in self._tokens]
