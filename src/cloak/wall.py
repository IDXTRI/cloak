"""The wall itself: hide before sending, restore after. Everything is kept in memory and nowhere else."""
from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field

from .detect import Found, find
from .names import Part
from .standins import POOLS, SHAPES
from .text import MARKS, fold, is_arabic, key

FIRST_NUMBER = 101
INITIALS = "XVUYOICDPJGKWTNSLRHFBMAEQZ"  # rare first letters of stand-ins come first


@dataclass
class Entry:
    """One real value and what stands in for it."""

    kind: str
    real: dict[str, str] = field(default_factory=dict)  # by script, "ar" or "en"; codes use ""
    stand: dict[str, str] = field(default_factory=dict)
    number: int = 0  # codes only
    group: str = ""  # names only
    person: int = -1  # names only: the line in the word list
    other: dict[str, str] = field(default_factory=dict)  # usual spelling in the script we have not seen
    sent: str = ""  # phones: how the stand-in was written


@dataclass
class Piece:
    """A stretch of text. `kind` is empty for text that was left alone."""

    text: str
    kind: str = ""
    real: str = ""
    start: int = 0
    end: int = 0
    guess: bool = False  # restored in a spelling the person never typed


@dataclass
class Result:
    pieces: list[Piece]
    leftovers: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "".join(p.text for p in self.pieces)


class Wall:
    """One conversation. The same person keeps the same stand-in from the first message to the last."""

    def __init__(self) -> None:
        self.entries: list[Entry] = []
        self._by_value: dict[tuple[str, str], Entry] = {}
        self._used: set[str] = set()  # keys of every word seen or handed out, so that no stand-in is already somebody
        self._number = FIRST_NUMBER - 1
        self._names: set[str] = set()
        self.always: dict[str, str] = {}  # text the person asked to hide: simplified text -> kind
        self.never: set[str] = set()  # text the person asked to leave alone

    # --- Out ------------------------------------------------------------------------------------------------------------
    def hide(self, source: str) -> Result:
        self._used |= {key(w) for w in re.findall(r"[^\W\d_]+(?:[-'][^\W\d_]+)*", source)}
        found = [f for f in find(source, frozenset(self._names)) if key(f.value) not in self.never]
        # Once hidden, hidden everywhere: a number may come back later without the word that gave it away.
        known = {fold(e.real[""]).text: e.kind for e in self.entries if e.number and e.kind != "person" and len(e.real[""]) > 3}
        known |= {f.value: f.kind for f in found if f.part is None and len(f.value) > 3}
        found = self._cover(source, found, {**known, **self.always})
        pieces: list[Piece] = []
        at = 0
        for f in found:
            if f.start > at:
                pieces.append(Piece(source[at : f.start], start=at, end=f.start))
            stand = self._stand_in(f, source[f.start : f.end], self._line_is_arabic(source, f.start))
            pieces.append(Piece(stand, f.kind, source[f.start : f.end], f.start, f.end))
            at = f.end
        if at < len(source):
            pieces.append(Piece(source[at:], start=at, end=len(source)))
        return Result(pieces)

    def _cover(self, source: str, found: list[Found], values: dict[str, str]) -> list[Found]:
        folded = fold(source)
        low = folded.text.lower()
        for wanted, kind in values.items():
            if wanted.lower() not in low or key(wanted) in self.never:
                continue
            for m in re.finditer(rf"(?<![^\W_]){re.escape(wanted)}(?![^\W_])", folded.text, re.I):
                a, b = folded.span(*m.span())
                touching = [f for f in found if f.start < b and a < f.end]
                if any(f.start <= a and b <= f.end for f in touching):
                    continue
                found = [f for f in found if f not in touching]
                a, b = min([a, *(f.start for f in touching)]), max([b, *(f.end for f in touching)])
                found.append(Found(kind, a, b, fold(source[a:b]).text if touching else wanted))
        return sorted(found, key=lambda f: f.start)

    def _stand_in(self, f: Found, raw: str, arabic_around: bool) -> str:
        return self._name(f.part, raw) if f.part else self._code(f, raw, arabic_around)

    @staticmethod
    def _line_is_arabic(source: str, at: int) -> bool:
        return is_arabic(source[max(source.rfind("\n", 0, at) + 1, at - 60) : at + 60].split("\n")[0])

    def _next_number(self) -> int:
        self._number += 1
        while str(self._number) in self._used:
            self._number += 1
        return self._number

    def _code(self, f: Found, raw: str, arabic_around: bool) -> str:
        value, style = f.value, ""
        if f.kind in ("email", "iban"):
            value = value.lower()
        if f.kind == "phone":
            digits, style = _phone_id(value)
            value = digits or value  # a number written in words has no digits
        elif f.kind in ("iban", "card", "national_id"):
            value = re.sub(r"\W", "", value)
        entry = self._by_value.get((f.kind, value))
        if entry is None:
            entry = Entry(f.kind, {"": raw}, number=self._next_number())
            shape = f.kind
            if shape == "address":
                words = any(c.isalpha() for c in raw)
                shape += "-ar" if (is_arabic(raw) if words else arabic_around) else "-en"
            entry.stand[""] = SHAPES[shape].format(n=entry.number, lead=value[:1])
            entry.sent = style
            self._by_value[f.kind, value] = entry
            self.entries.append(entry)
        if f.kind == "phone" and style == "world" and value.startswith("9665"):
            return f"+9665XXXX{entry.number}"
        return entry.stand[""]

    def _initial(self, letter: str) -> str:
        """Every real initial gets its own other letter, one that no stand-in name begins with."""
        entry = self._by_value.get(("initial", letter))
        if entry is None:
            used = {e.stand["en"] for e in self.entries if e.group == "initial"}
            entry = Entry("person", {"en": letter}, {"en": next(c for c in INITIALS if c not in used)}, group="initial")
            self._by_value["initial", letter] = entry
            self.entries.append(entry)
        return entry.stand["en"]

    def _name(self, part: Part, raw: str) -> str:
        if part.initial:
            return self._initial(raw)
        script = "ar" if is_arabic(raw) else "en"
        cut = script == "ar" and part.known is not None and part.known.arabic.startswith("ال") and raw.startswith("ل") and not key(raw).startswith("ال")
        shown = "ا" + raw if cut else raw  # "for the X" is written with one letter missing
        self._names.add(key(shown))
        entry = self._by_value.get((script, key(shown)))
        if entry is None and part.known is not None:
            entry = next((e for e in self.entries if e.group != "initial" and e.person == part.known.person and script not in e.real), None)
            if entry is not None:
                entry.real[script] = shown
                self._by_value[script, key(shown)] = entry
        if entry is None:
            entry = self._new_name(part, shown, script)
            self._by_value[script, key(shown)] = entry
        stand = entry.stand.get(script) or entry.stand[""]
        return stand[1:] if cut and stand.startswith("ال") else stand

    def _new_name(self, part: Part, shown: str, script: str) -> Entry:
        if part.known:
            group = part.known.group
        elif part.family:
            group = "family" if script == "ar" or shown.lower().startswith(("al", "el")) else "western-family"
        else:
            group = ("woman" if part.woman else "man") if script == "ar" else "western-first"
        entry = Entry("person", {script: shown}, group=group)
        if part.known:
            entry.person = part.known.person
            entry.other = {"ar": part.known.arabic, "en": _pretty(part.known.latin)}
        for arabic, latin in POOLS[group]:
            if not {key(arabic), key(latin)} & self._used:
                self._used |= {key(arabic), key(latin)}
                entry.stand = {"ar": arabic, "en": latin}
                break
        else:  # more people than invented names: fall back to a code
            entry.number = self._next_number()
            entry.stand = {"": SHAPES["person"].format(n=entry.number)}
        self.entries.append(entry)
        return entry

    # --- Back -----------------------------------------------------------------------------------------------------------
    def restore(self, answer: str) -> Result:
        """Put the real values back, also where the chatbot bent the stand-ins a little."""
        from .restore import restore  # kept apart: it is the longest rule book here

        return restore(self.entries, answer)

    # --- Corrections by hand ----------------------------------------------------------------------------------------------
    def hide_also(self, text: str, kind: str = "other") -> None:
        text = fold(text).text.strip()
        if text:
            self.never.discard(key(text))
            self.always[text] = kind

    def leave(self, text: str) -> None:
        text = fold(text).text.strip()
        self.always = {t: k for t, k in self.always.items() if key(t) != key(text)}
        self.never.add(key(text))


def _phone_id(value: str) -> tuple[str, str]:
    """The same number however it is written, and whether it was written for calling from abroad."""
    digits = re.sub(r"\D", "", value)
    world = value.lstrip("( ").startswith("+") or digits.startswith("00") or digits.startswith("966")
    digits = re.sub(r"^00", "", digits)
    if digits.startswith("9660"):
        digits = "966" + digits[4:]
    if not world and digits.startswith("0") and len(digits) == 10:
        digits = "966" + digits[1:]
    return digits, "world" if world else "local"


def _pretty(latin: str) -> str:
    """The word list says "Alqahtani"; people usually write "Al-Qahtani"."""
    return f"Al-{latin[2:].capitalize()}" if re.match(r"Al[a-z]{4,}", latin) else latin


def hide(text: str) -> tuple[str, Wall]:
    """Shortcut for scripts: the safe text and the wall that can undo it."""
    wall = Wall()
    return wall.hide(text).text, wall


__all__: Iterable[str] = ["MARKS", "Entry", "Piece", "Result", "Wall", "hide"]
