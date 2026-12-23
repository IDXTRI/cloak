"""Recognising stand-ins that came back slightly different, and putting the real values in their place.

What a chatbot may do to a stand-in, and what still works:
  codes   other case, spaces or dashes inside, bold marks, Arabic digits, a missing or changed front ("05", "SA", "mail")
  names   capitals, small letters, a missing or added "Al", attached Arabic letters, vowel marks and endings,
          the other script, and Latin spellings with the same consonants ("Lojayn" for "Lujain")
"""
from __future__ import annotations

import re
import unicodedata
from typing import NamedTuple

from .names import lexicon
from .text import MARKS, fold, key

M = f"[{MARKS}]*"
SEP = r"[\s*_\-‐‑–.]{0,3}"
X = r"[xX×хХ]"
LEFT = r"(?<![^\W_])"
RIGHT = r"(?![^\W_])"
SAME = {"ا": "[اأإآ]", "أ": "[اأإآ]", "إ": "[اأإآ]", "ي": "[يىی]", "ى": "[يى]", "ك": "[كک]", "ؤ": "(?:ؤ|و|ئ)", "ة": "[ةه]"}
ENGLISH = frozenset("""fires fears ferrous forces ferris mason amazon mizzen moisten basal basalt bushel bashir anise annex hither hidden
    talon italian tamam tomcat ramps rooms marwen brown quiet quiz queen quinine averse every ivory avenue morrow marlow hollows halls holes
    latency lennix sudden satin sitting totem rowing ruin rain razing raisin reason risen lesion lagoon legion""".split())


NO_TANWEEN = frozenset("عمر أحمد إبراهيم إسماعيل يوسف يعقوب إسحاق يونس إدريس موسى عيسى يحيى سليمان عثمان سلمان عدنان مروان عمران غسان حمدان زيدان شعبان رمضان يزيد أشرف أكرم أمجد أيمن أنور أسعد أسامة حمزة طلحة معاوية".split())


NOT_A_FAMILY = re.compile("(?:شعاب|شعب|جزر|[أا]حجار|حجر|كائنات|حيوانات|مستعمرات) +ال?$|(?:الشعاب|الجزر|الشعب|الأحجار) +$")


class Hit(NamedTuple):
    start: int
    end: int
    text: str
    kind: str
    guess: bool = False


def restore(entries: list, answer: str):  # type: ignore[no-untyped-def, type-arg]
    from .wall import Piece, Result

    hits: list[Hit] = []
    folded = fold(answer)
    for e in entries:
        if e.group == "initial":
            continue
        if e.number:
            for h in _code_hits(e, folded.text):
                a, b = folded.span(h.start, h.end)
                hits.append(h._replace(start=a, end=b))
        else:
            hits += _name_hits(e, answer)
    hits += _initials(entries, answer, hits)
    hits.sort(key=lambda h: (h.start, -(h.end - h.start)))
    pieces: list[Piece] = []
    at = 0
    for h in hits:
        if h.start < at:
            continue
        if h.start > at:
            pieces.append(Piece(answer[at : h.start], start=at, end=h.start))
        pieces.append(Piece(h.text, h.kind, answer[h.start : h.end], h.start, h.end, h.guess))
        at = h.end
    if at < len(answer):
        pieces.append(Piece(answer[at:], start=at, end=len(answer)))
    rest = " ".join(p.text for p in pieces if not p.kind)
    left = [m.group() for m in re.finditer(rf"{LEFT}\w{{0,6}}?{X}{{3,}}[\s-]?\d*", rest)]
    left += [s for e in entries if not e.number and e.group != "initial" for s in e.stand.values() if re.search(LEFT + re.escape(s) + RIGHT, rest, re.I)]
    return Result(pieces, left)


def _initials(entries: list, t: str, hits: list[Hit]) -> list[Hit]:  # type: ignore[type-arg]
    """ "L. Al-Yasmini": the letter belongs to the stand-in's first name, so it has to change as well."""
    letters = {e.stand["en"]: e.real["en"] for e in entries if e.group == "initial"}
    firsts = [e for e in entries if not e.number and e.group != "initial" and not e.group.endswith("family")]
    found = []
    for h in hits:
        if letters:  # letters we handed out ourselves, on either side of a name
            before = re.search(r"(?<![\w.])(?:[A-Z]\.[ \u00a0]?){1,3}$", t[max(0, h.start - 10) : h.start])
            after = re.match(r"[ \u00a0]([A-Z])\.", t[h.end : h.end + 4])
            mine = [max(0, h.start - 10) + before.start() + m.start() for m in re.finditer("[A-Z]", before.group())] if before else []
            mine += [h.end + 1] if after else []
            mine = [at for at in mine if t[at] in letters]
            found += [Hit(at, at + 1, letters[t[at]], "person") for at in mine]
            if mine:
                continue
        m = re.search(r"(?<![\w.])([A-Z])\.[ \u00a0]?$", t[max(0, h.start - 4) : h.start])
        owners = {_real(e, "en")[0][:1] for e in firsts if m and e.stand["en"].startswith(m.group(1))}
        if m and len(owners) == 1 and (letter := owners.pop()).isascii():
            at = max(0, h.start - 4) + m.start(1)
            found.append(Hit(at, at + 1, letter.upper(), "person"))
    return found


STARRED = {"phone": r"0?5", "iban": "SA", "secret": "KEY", "birthdate": "DATE", "plate": "PLATE", "ip": "IP", "host": "HOST", "username": "user", "national_id": "[12]", "card": "4"}


# --- Codes ----------------------------------------------------------------------------------------------------------------
def _code_hits(e, t: str):  # type: ignore[no-untyped-def]
    digits = SEP.join(str(e.number))
    core = rf"{X}(?:{SEP}{X}){{1,7}}{SEP}{digits}(?!\d)"
    front, back = "", ""
    if e.kind == "phone":
        front = rf"(?:(?P<world>(?:\+|00)?{SEP}966\)?{SEP}(?:\(?0\)?)?{SEP}(?:5{SEP})?)|(?P<home>0?{SEP}5{SEP}|0{SEP}))?"
    elif e.kind == "national_id":
        front = rf"(?:[A-Z\d]{SEP})?"
    elif e.kind == "iban":
        front = rf"(?:S{SEP}A{SEP})?"
    elif e.kind == "card":
        front = rf"(?:4{SEP})?"
    elif e.kind == "email":
        front, back = rf"(?:(?:e-?)?mail{SEP})?", r"(?:\s?(?:@|\[at\]|\(at\)|\bat\b)\s?example\s?(?:\.|\[dot\]|\(dot\)|\bdot\b)\s?com)?"
    elif e.kind == "secret":
        front = rf"(?:KEY{SEP})?"
    elif e.kind == "birthdate":
        front = rf"(?:DATE{SEP})?"
    elif e.kind == "plate":
        front = rf"(?:PLATE{SEP})?"
    elif e.kind == "username":
        front = rf"(?:user{SEP})?"
    elif e.kind in ("ip", "host"):
        front = rf"(?:{e.kind}{SEP})?"
    elif e.kind == "address":
        front, back = r"(?:(?:(?:ال|(?<=ل)ل)?شارع|\b(?:Street|St\.))(?:\*\*\s+\*\*|\s+))?", r"(?:(?:\*\*\s+\*\*|\s+)(?:Street|Str?\b\.?|شارع(?!\s+[ء-يX])))?"
    for m in re.finditer(rf"(?<![^\W_اأإآبةتثجحخدذرزسشصضطظعغفقكلمنهويىئؤء])(?:{front})(?:{core}){back}", t, re.I):
        if len(re.sub(rf"[^{X[1:-1]}]", "", m.group())) < 4 and t[m.start()] in X:
            continue  # three X's and nothing in front could be anybody's error code
        start = m.start()
        while start < m.end() and t[start] in " *_-.":
            start += 1
        real = _written_like(e, m)
        if m.group().count("**") == 1 and t.startswith("**", m.end()) and not t.startswith("**", max(0, start - 2)):
            real = "**" + real  # "SA**XXXX103**"
        yield Hit(start, m.end(), real, e.kind)
    if start_word := STARRED.get(e.kind):  # "05****101": some chatbots draw the X's as stars or dots
        for m in re.finditer(rf"(?<![^\W_])(?:{start_word})[ -]?[*•●∙·]{{3,8}}[ -]?{e.number}(?!\d)", t, re.I):
            yield Hit(m.start(), m.end(), e.real[""], e.kind)


def _written_like(e, m: re.Match[str]) -> str:  # type: ignore[no-untyped-def]
    if e.kind == "person":
        return _real(e, "ar" if re.search("[ء-ي]", m.string[max(0, m.start() - 20) : m.end() + 20]) else "en")[0]
    real: str = e.real[""]
    if e.kind == "address" and "STREET" in m.group():
        return real.upper()
    if e.kind != "phone":
        return real
    from .wall import _phone_id

    digits, style = _phone_id(fold(real).text)
    if not digits.startswith("9665"):
        return real
    if m.group("world") and style == "local":
        return ("00" if m.group("world").startswith("00") else "+") + digits
    if m.group("home") and style == "world":
        return "0" + digits[3:]
    return real


# --- Names ------------------------------------------------------------------------------------------------------------------
def _name_hits(e, t: str):  # type: ignore[no-untyped-def]
    yield from _arabic_hits(e, t)
    yield from _latin_hits(e, t)


def _real(e, script: str) -> tuple[str, bool]:  # type: ignore[no-untyped-def]
    if script in e.real:
        return e.real[script], False
    if e.other.get(script):
        return e.other[script], True
    return next(iter(e.real.values())), False


def _spellings(script: str, stand: str) -> list[str]:
    known = lexicon().get(key(stand))
    if known is None:
        return [key(stand)]
    return [w for w, k in lexicon().items() if k.person == known.person and ("\u0600" <= w[0] <= "\u06ff") == (script == "ar")] + [key(stand)]


def _loose(word: str) -> str:
    return M.join(SAME.get(c, c) for c in word) + M


def _arabic_hits(e, t: str):  # type: ignore[no-untyped-def]
    stand = e.stand["ar"]
    family = stand.startswith("ال")
    bare = [w[2:] if family and w.startswith("ال") else w for w in _spellings("ar", stand)] + [stand[2:] if family else stand]
    words = "|".join(sorted({_loose(w) for w in bare}, key=len, reverse=True))
    glue = rf"(?P<glue>[وف]?{M}[بكل]?{M})"
    article = rf"(?P<article>[اأ]{M}ل{M} ?|(?<=ل)ل{M}|(?<=ل{chr(0x650)})ل{M})?" if family else "(?P<article>)"
    ending = "(?:[ةه]|ين|ون)?" if family else "(?P<extra>[ةه])?" if e.group == "woman" and not stand.endswith(("ة", "ه", "ا")) else ""
    for m in re.finditer(rf"{LEFT}{glue}{article}(?P<name>{words})(?P<tail>{ending}{M}ا?{M}){RIGHT}", t):
        real, guess = _real(e, "ar")
        if not family and ending and m.group("extra"):  # "لجينة" for "لجين"
            yield Hit(m.start() + len(m.group("glue")), m.end(), _real(e, "ar")[0], "person", _real(e, "ar")[1])
            continue
        glue_text, art, tail = m.group("glue"), m.group("article") or "", m.group("tail")
        kept = "".join(re.findall(rf"[{MARKS}]+$", m.group("name")))  # the vowel at the end belongs to the grammar, not to the name
        tail = kept + tail
        real_article = real.startswith("ال")
        if family and tail.startswith(("ة", "ه")) and NOT_A_FAMILY.search(t, max(0, m.start() - 14), m.start()):
            continue  # a coral reef
        if family and real_article:
            if not art:
                real = real[2:]
            elif not art.startswith(("ا", "أ")):
                real = art + real[2:]
        elif family and art and not art.startswith(("ا", "أ")):
            real = real if glue_text.rstrip("ًٌٍَُِّْ").endswith("ل") else real
        elif not family and real_article and re.sub(rf"[{MARKS}]", "", glue_text).endswith("ل"):
            real = "ل" + real[2:]
        if "ا" in tail and re.search("[ةاءىه]$", real):
            tail = tail.replace("ا", "")
        if e.group == "woman" or real in NO_TANWEEN:  # "لعمر", never "لعمرٍ"
            tail = re.sub("[ًٍ]|ا(?=[ً]?$)", "", tail.replace("ٌ", "ُ"))
        yield Hit(m.start() + len(glue_text), m.end(), real + tail, "person", guess)
    if e.group.startswith("western") and len(stand) >= 5:
        for m in re.finditer(rf"{LEFT}[وفبلك]?(?P<name>[ء-ي]{{5,}}){RIGHT}", t):
            name = key(m.group("name"))
            if name != key(stand) and re.sub(r"(.)\1", r"\1", name) == key(stand):
                yield Hit(m.start("name"), m.end(), *(lambda r: (r[0], "person", r[1]))(_real(e, "ar")))
    if e.group.startswith("western") and len(stand) >= 6:  # long foreign names lose or change a letter in Arabic
        for m in re.finditer(rf"{LEFT}[وفبلك]?(?P<name>{key(stand)[0]}[ء-ي]{{4,}}){RIGHT}", t.translate(str.maketrans("أإآ", "ااا"))):
            if key(m.group("name")) != key(stand) and _distance(key(m.group("name")), key(stand)) == 1:
                yield Hit(m.start("name"), m.end(), *(lambda r: (r[0], "person", r[1]))(_real(e, "ar")))


def _consonants(word: str) -> str:
    word = word.lower().replace("ph", "f").replace("kh", "x").replace("gh", "g").replace("q", "k").replace("ck", "k").replace("z", "s")
    word = word[:1] + re.sub(r"[aeiouyw'\-]", "", word[1:])
    return re.sub(r"(.)\1+", r"\1", word)


def _distance(a: str, b: str) -> int:
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        last, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            last, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, last + (x != y))
    return row[-1]


_LATIN = "A-Za-zÀ-ÖØ-öø-ɏḀ-ỿ"
LATIN_WORD = re.compile(rf"(?<![0-9{_LATIN}])(?P<al>[AaEe][Ll](?:[\s\-‐‑–'’]{{1,2}}|(?=[A-Za-z]{{5}})))?(?P<name>[{_LATIN}]{{3,}})(?![0-9{_LATIN}])")


def _latin_hits(e, t: str):  # type: ignore[no-untyped-def]
    stand = e.stand["en"]
    family = stand.startswith("Al-")
    core = stand[3:] if family else stand
    exact = {re.sub("^al", "", w) if family else w for w in _spellings("en", stand)} | {core.lower()}
    for m in LATIN_WORD.finditer(t):
        name, al = m.group("name"), m.group("al") or ""
        start = m.start()
        if not family and al:  # "Al" belongs to the word itself, as in "Alex"
            if al.strip(" -‐‑–'’") == al:
                name = al + name
            else:
                start, al = m.start("name"), ""
        name = "".join(c for c in unicodedata.normalize("NFD", name) if not unicodedata.combining(c))  # "Firās"
        low, plural = name.lower(), ""
        if low not in exact and low.endswith("s") and low[:-1] in exact:
            low, name, plural = low[:-1], name[:-1], "" if low.endswith("ss") else name[-1]  # "Firass" is a spelling, not a plural
        if low not in exact and not _sounds_like(name, core, bool(al)):
            continue
        real, guess = _real(e, "en")
        if family and not al:
            real = re.sub(r"^[AaEe]l[ -](?=\w)", "", real)
        if al and al[0] == "a" and name[0].isupper():
            real = re.sub(r"^A(?=l[ -])", "a", real)  # keep "al-" small where the chatbot did
        if name.isupper() and len(name) > 3:
            real = real.upper()
        elif name.islower() and not al.strip(" -‐‑–'’").istitle():
            real = real.lower()
            if al and al.isalpha() and t[max(0, start - 1) : start] in {".", "_", "@", "-"}:  # "sarah.alqahtani" in a user name
                real = re.sub("^al-", "al", real)
        yield Hit(start, m.end(), real + plural, "person", guess)


def _sounds_like(name: str, core: str, after_al: bool) -> bool:
    if len(name) < 4 or not (name[0].isupper() or after_al) or name.lower() in ENGLISH:
        return False
    return name[0].lower() == core[0].lower() and _consonants(name) == _consonants(core) and _distance(_vowels(name), _vowels(core)) <= 1


def _vowels(word: str) -> str:
    """People write the same Arabic vowel as o or u, and as e, i or y."""
    return re.sub(r"(.)\1+", r"\1", word.lower().replace("ou", "u").translate(str.maketrans("oey", "uii")))
