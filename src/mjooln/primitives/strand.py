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

import string
import re
from typing import Self, Callable

from mjooln.environment import (
    WORD__MINIMUM_LENGTH,
    KEY__WORD_SEPARATOR,
    ATOM__CLASS_SEPARATOR,
)
from mjooln.exception import InvalidKey, AngryElf, BadWord, PixieInPipeline
from mjooln.core import Seed, Glass
from mjooln.primitives.sentence import Sentence


class Strand(str):
    """
    Defines strand string with limitations:

    - Minimum length is 2
    - Allowed characters are:

        - Lower case ascii (a-z)
        - Digits (0-9)
        - Underscore (``_``)
        - Double underscore (``__``)

    - Underscore and digits can not be the first character
    - Underscore can not be the last character
    - The double underscore act as separator for :class:`.Sentence`
      in the strand
    - Triple underscore is reserved for separating strands from other strands or
      seeds, such as in class :class:`.Atom`

    Sample strands::

        "simple"

        "with_longer_name"
        "digit1"
        "longer_digit2"
        "word_one__word_two__word_three"
        "word1__word2__word3"
        "word_1__word_2__word_3"

    """

    REGEX = rf"(?!.*{ATOM__CLASS_SEPARATOR}.*)[a-z][a-z_0-9]*[a-z0-9]"
    _REGEX = re.compile(REGEX)

    @classmethod
    def is_seed(cls, str_: str):
        return cls._REGEX.fullmatch(str_) is not None

    @classmethod
    def from_seed(cls, seed: str):
        """Create Strand from seed string"""
        return cls(seed)

    @classmethod
    def from_sentences(cls, *args):
        """Create Strand from sentences: Strand.from_sentences('sentence1', 'sentence2') or Strand.from_sentences(['sentence1', 'sentence2'])"""
        if len(args) == 1:
            arg = args[0]
            if isinstance(arg, (tuple, list)):
                sentences = tuple(Sentence(s) if not isinstance(s, Sentence) else s for s in arg)
                return cls(KEY__WORD_SEPARATOR.join(str(s) for s in sentences))
            return cls(arg)
        sentences = tuple(Sentence(s) if not isinstance(s, Sentence) else s for s in args)
        return cls(KEY__WORD_SEPARATOR.join(str(s) for s in sentences))

    def __new__(cls, strand: str | list | tuple, *args) -> Self:
        if args:
            strand = [strand] + list(args)
        # Handle different input types
        if isinstance(strand, (list, tuple)):
            # Convert each element to Sentence and join
            sentences = tuple(Sentence(s) if not isinstance(s, Sentence) else s for s in strand)
            strand_str = KEY__WORD_SEPARATOR.join(str(s) for s in sentences)
        else:
            strand_str = strand

        # Allow empty string for Strand.none()
        if not strand_str:
            return super().__new__(cls, strand_str)
        
        # Validate the complete strand
        if not cls.is_seed(strand_str):
            raise InvalidKey(f"Invalid strand: '{strand_str}'")

        return super().__new__(cls, strand_str)

    def __repr__(self):
        return f"Strand('{self}')"
    
    @classmethod
    def none(cls):
        """Return Strand representation of None (empty string)
        
        Returns:
            Strand(''): Empty string Strand
            
        Examples:
            >>> Strand.none()
            Strand('')
            >>> Strand.none().is_none()
            True
        """
        return cls("")
    
    def is_none(self) -> bool:
        """Check if this Strand is the none value (empty string)
        
        Returns:
            bool: True if strand is empty string
            
        Examples:
            >>> Strand("user__profile").is_none()
            False
            >>> Strand.none().is_none()
            True
            >>> Strand("").is_none()
            True
        """
        return len(self) == 0

    # Sentence-level operations
    
    def sentences(self) -> tuple[Sentence, ...]:
        """Split strand into tuple of Sentences (double-underscore separated)
        
        Returns:
            Tuple of Sentence objects
            
        Examples:
            >>> strand = Strand("user__profile__data")
            >>> strand.sentences()
            (Sentence('user'), Sentence('profile'), Sentence('data'))
        """
        return tuple(Sentence(s) for s in self.split(KEY__WORD_SEPARATOR))
    
    def filter_sentences(self, predicate: Callable[[Sentence], bool]) -> 'Strand':
        """Filter sentences by predicate and return new Strand
        
        Args:
            predicate: Function that takes a Sentence and returns bool
            
        Returns:
            New Strand with filtered sentences
            
        Examples:
            >>> strand = Strand("a__bb__ccc")
            >>> strand.filter_sentences(lambda s: len(s) > 1)
            Strand('bb__ccc')
        """
        filtered = tuple(s for s in self.sentences() if predicate(s))
        if not filtered:
            raise InvalidKey("Filter resulted in empty strand")
        return Strand(KEY__WORD_SEPARATOR.join(filtered))
    
    def map_sentences(self, func: Callable[[Sentence], Sentence | str]) -> 'Strand':
        """Apply function to each sentence and return new Strand
        
        Args:
            func: Function that takes a Sentence and returns a Sentence or str
            
        Returns:
            New Strand with mapped sentences
            
        Examples:
            >>> strand = Strand("user__profile")
            >>> strand.map_sentences(lambda s: s[:3])  # First 3 chars
            Strand('use__pro')
        """
        mapped = tuple(func(s) for s in self.sentences())
        return Strand(KEY__WORD_SEPARATOR.join(str(s) for s in mapped))

    @property
    def first_sentence(self):
        """Return first sentence"""
        return self.sentences()[0]

    @property
    def last_sentence(self):
        """Return last sentence"""
        return self.sentences()[-1]
    
    @property
    def sentence_count(self) -> int:
        """Return number of sentences in strand"""
        return len(self.sentences())

    @property
    def first(self):
        """Return first sentence (alias for first_sentence)"""
        return self.first_sentence

    @property
    def last(self):
        """Return last sentence (alias for last_sentence)"""
        return self.last_sentence

    def __add__(self, other):
        """Add sentences or strands together"""
        if isinstance(other, Strand):
            return Strand(self.sentences() + other.sentences())
        elif isinstance(other, Sentence):
            return Strand(self.sentences() + (other,))
        elif isinstance(other, str):
            return Strand(self.sentences() + (Sentence(other),))
        return NotImplemented

    def __radd__(self, other):
        """Support Sentence + Strand"""
        if isinstance(other, Sentence):
            return Strand((other,) + self.sentences())
        elif isinstance(other, str):
            return Strand((Sentence(other),) + self.sentences())
        return NotImplemented
    
    def __sub__(self, other):
        """Subtract (remove) sentence from Strand
        
        Removes the first occurrence of the sentence from the strand.
        Behavior depends on PRIMITIVES__STRICT_OPERATORS:
        - Strict mode (True): Raises InvalidKey if sentence not found or result empty
        - Lenient mode (False): Returns unchanged if not found, returns single sentence if one remains
        
        Args:
            other: Sentence or string to remove
            
        Returns:
            New Strand with sentence removed (or Sentence if only one sentence remains)
            
        Raises:
            InvalidKey: In strict mode, if sentence not found or result would be empty
            
        Examples:
            >>> strand = Strand("user__profile__data")
            >>> strand - "profile"
            Strand('user__data')
            >>> strand = Strand("admin__user__admin")
            >>> strand - "admin"  # Removes first occurrence
            Strand('user__admin')
            
            >>> # Lenient mode
            >>> strand = Strand("user__profile")
            >>> strand - "notfound"  # Returns unchanged
            Strand('user__profile')
        """
        from mjooln.environment import PRIMITIVES__STRICT_OPERATORS
        
        # Convert to string for comparison
        sentence_str = str(other)
        
        # Get list of sentences
        sentences_list = list(self.sentences())
        
        # Find and remove first occurrence
        found = False
        for i, sentence in enumerate(sentences_list):
            if str(sentence) == sentence_str:
                sentences_list.pop(i)
                found = True
                break
        
        if not found:
            if PRIMITIVES__STRICT_OPERATORS:
                raise InvalidKey(f"Sentence '{sentence_str}' not found in strand '{self}'")
            else:
                # Lenient mode: return unchanged
                return self
        
        if not sentences_list:
            if PRIMITIVES__STRICT_OPERATORS:
                raise InvalidKey(f"Cannot remove '{sentence_str}' from '{self}' - would result in empty strand")
            else:
                # Lenient mode: return single sentence (can't have empty strand)
                # This shouldn't happen normally but return unchanged for safety
                return self
        
        # If only one sentence left, return as Sentence
        if len(sentences_list) == 1:
            return sentences_list[0]
        
        return Strand(KEY__WORD_SEPARATOR.join(str(s) for s in sentences_list))
    
    def __truediv__(self, other):
        """Divide (remove last occurrence of sentence) from Strand
        
        Removes the LAST occurrence of the sentence from the strand.
        Behavior depends on PRIMITIVES__STRICT_OPERATORS:
        - Strict mode (True): Raises InvalidKey if sentence not found or result empty
        - Lenient mode (False): Returns unchanged if not found, returns single sentence if one remains
        
        Args:
            other: Sentence or string to remove
            
        Returns:
            New Strand with last occurrence of sentence removed (or Sentence if only one sentence remains)
            
        Raises:
            InvalidKey: In strict mode, if sentence not found or result would be empty
            
        Examples:
            >>> strand = Strand("admin__user__admin")
            >>> strand / "admin"  # Removes LAST occurrence
            Strand('admin__user')
            >>> strand = Strand("user__profile__data")
            >>> strand / "data"
            Strand('user__profile')
            
            >>> # Lenient mode
            >>> strand = Strand("user__profile")
            >>> strand / "notfound"  # Returns unchanged
            Strand('user__profile')
        """
        from mjooln.environment import PRIMITIVES__STRICT_OPERATORS
        
        # Convert to string for comparison
        sentence_str = str(other)
        
        # Get list of sentences
        sentences_list = list(self.sentences())
        
        # Find and remove last occurrence
        found = False
        for i in range(len(sentences_list) - 1, -1, -1):
            if str(sentences_list[i]) == sentence_str:
                sentences_list.pop(i)
                found = True
                break
        
        if not found:
            if PRIMITIVES__STRICT_OPERATORS:
                raise InvalidKey(f"Sentence '{sentence_str}' not found in strand '{self}'")
            else:
                # Lenient mode: return unchanged
                return self
        
        if not sentences_list:
            if PRIMITIVES__STRICT_OPERATORS:
                raise InvalidKey(f"Cannot remove '{sentence_str}' from '{self}' - would result in empty strand")
            else:
                # Lenient mode: return unchanged
                return self
        
        # If only one sentence left, return as Sentence
        if len(sentences_list) == 1:
            return sentences_list[0]
        
        return Strand(KEY__WORD_SEPARATOR.join(str(s) for s in sentences_list))
    
    def __floordiv__(self, other):
        """Floor divide (remove first occurrence of sentence) from Strand
        
        Removes the FIRST occurrence of the sentence from the strand.
        This is the same as __sub__ but using // operator for symmetry.
        Behavior depends on PRIMITIVES__STRICT_OPERATORS:
        - Strict mode (True): Raises InvalidKey if sentence not found or result empty
        - Lenient mode (False): Returns unchanged if not found, returns single sentence if one remains
        
        Args:
            other: Sentence or string to remove
            
        Returns:
            New Strand with first occurrence of sentence removed (or Sentence if only one sentence remains)
            
        Raises:
            InvalidKey: In strict mode, if sentence not found or result would be empty
            
        Examples:
            >>> strand = Strand("admin__user__admin")
            >>> strand // "admin"  # Removes FIRST occurrence
            Strand('user__admin')
            >>> strand = Strand("user__profile__data")
            >>> strand // "user"
            Strand('profile__data')
            
            >>> # Lenient mode
            >>> strand = Strand("user__profile")
            >>> strand // "notfound"  # Returns unchanged
            Strand('user__profile')
        """
        from mjooln.environment import PRIMITIVES__STRICT_OPERATORS
        
        # Convert to string for comparison
        sentence_str = str(other)
        
        # Get list of sentences
        sentences_list = list(self.sentences())
        
        # Find and remove first occurrence
        found = False
        for i, sentence in enumerate(sentences_list):
            if str(sentence) == sentence_str:
                sentences_list.pop(i)
                found = True
                break
        
        if not found:
            if PRIMITIVES__STRICT_OPERATORS:
                raise InvalidKey(f"Sentence '{sentence_str}' not found in strand '{self}'")
            else:
                # Lenient mode: return unchanged
                return self
        
        if not sentences_list:
            if PRIMITIVES__STRICT_OPERATORS:
                raise InvalidKey(f"Cannot remove '{sentence_str}' from '{self}' - would result in empty strand")
            else:
                # Lenient mode: return unchanged
                return self
        
        # If only one sentence left, return as Sentence
        if len(sentences_list) == 1:
            return sentences_list[0]
        
        return Strand(KEY__WORD_SEPARATOR.join(str(s) for s in sentences_list))

    @classmethod
    def from_branch(cls, branch: str):
        """Create Strand from path-like string: 'some/strand/path'"""
        sentences = tuple(Sentence(x) for x in branch.split("/"))
        return cls(KEY__WORD_SEPARATOR.join(sentences))

    def parts(self, parts: int|slice|None=None, join:bool=False):
        """Get parts of the strand (sentences)
        
        Args:
            parts: Index, slice, or None for all sentences
            join: If True, join with KEY__WORD_SEPARATOR
            
        Returns:
            List of strings or joined string
        """
        sentences = self.sentences()
        if parts is None:
            selected = sentences
        else:
            selected = sentences[parts] if isinstance(parts, slice) else (sentences[parts],)
        
        if join:
            return KEY__WORD_SEPARATOR.join(str(s) for s in selected)
        else:
            return [str(s) for s in (selected if isinstance(selected, tuple) else (selected,))]


    def branch(self):
        """Return strand as path: 'word1__word2' -> 'word1/word2'"""
        return self.with_separator("/")

    def with_separator(self, separator: str):
        """Replace __ separator with custom separator"""
        return separator.join(str(s) for s in self.sentences())


if __name__ == '__main__':
    strand = Strand("asdf__asd_asd__asdf")
    print(strand.parts())
