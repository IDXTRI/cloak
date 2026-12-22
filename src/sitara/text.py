"""Reading text the way a person does: ٠٥٥ equals 055, and invisible marks do not count."""
from __future__ import annotations

import unicodedata
from typing import NamedTuple

MARKS = "\u064b-\u0652\u0670\u0640"  # vowel marks, and the line that stretches a word
_INVISIBLE = {*range(0x200B, 0x2010), *range(0x202A, 0x202F), *range(0x2066, 0x206A), 0xFEFF, 0xAD}
_MARKS = {*range(0x064B, 0x0653), 0x0670, 0x0640}
_SAME_LETTER = str.maketrans("أإآٱةؤئ", "ااااهوي")


class Folded(NamedTuple):
    """Simplified text plus, for each of its characters, the place it came from."""

    text: str
    origin: list[int]
    source: str

    def span(self, start: int, end: int) -> tuple[int, int]:
        """Where a stretch of the simplified text sits in the original."""
        stop = self.origin[end - 1] + 1
        while stop < len(self.source) and ord(self.source[stop]) in _MARKS:
            stop += 1
        return self.origin[start], stop


def fold(source: str) -> Folded:
    out: list[str] = []
    origin: list[int] = []
    for i, c in enumerate(source):
        code = ord(c)
        if code >= 0x80:
            if code in _MARKS or code in _INVISIBLE:
                continue
            if c.isdecimal():
                c = str(unicodedata.decimal(c))
            elif c.isspace() and c != "\n":
                c = " "
            elif 0xFF01 <= code <= 0xFF5E:
                c = chr(code - 0xFEE0)
        out.append(c)
        origin.append(i)
    return Folded("".join(out), origin, source)


def is_arabic(text: str) -> bool:
    arabic = sum("\u0600" <= c <= "\u06ff" for c in text)
    return arabic > sum(c.isascii() and c.isalpha() for c in text)


def key(word: str) -> str:
    """The form used to compare names: no case, no hyphens, one shape per Arabic letter."""
    word = "".join(c for c in word if c.isalnum() and ord(c) not in _MARKS)
    return word.lower().translate(_SAME_LETTER)
