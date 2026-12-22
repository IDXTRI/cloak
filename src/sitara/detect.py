"""What to hide. A false alarm costs little, because the real value comes back in the answer. A miss cannot be undone."""
from __future__ import annotations

import math
import re
from collections.abc import Iterator
from typing import NamedTuple

from .names import Part, find_names
from .text import Folded, fold, is_arabic


class Found(NamedTuple):
    kind: str
    start: int  # in the original text
    end: int
    value: str  # simplified: plain digits, no invisible marks
    part: Part | None = None


# --- Checks -----------------------------------------------------------------------------------------------------------
def luhn(digits: str) -> bool:
    total = 0
    for i, c in enumerate(reversed(digits)):
        n = int(c) * (2 if i % 2 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


def iban_ok(text: str) -> bool:
    s = re.sub(r"[ -]", "", text).upper()
    if not 15 <= len(s) <= 34:
        return False
    return int("".join(str(int(c, 36)) for c in s[4:] + s[:4])) % 97 == 1


def entropy(text: str) -> float:
    return -sum(p * math.log2(p) for p in (text.count(c) / len(text) for c in set(text)))


# --- Secrets ----------------------------------------------------------------------------------------------------------
TOKENS = re.compile(
    r"(?<![A-Za-z0-9_])(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{30,}|glpat-[\w-]{16,}|(?:AKIA|ASIA)[0-9A-Z]{12,}|AIza[\w-]{25,}"
    r"|xox[abeprs]-[\w-]{10,}|(?:sk|pk|rk)[-_][\w-]{16,}|hf_[A-Za-z0-9]{20,}|hooks\.slack\.com/services/[\w/]{20,}|discord(?:app)?\.com/api/webhooks/[\w/-]{20,}|npm_[A-Za-z0-9]{20,}|SG\.[\w-]{16,}\.[\w-]{16,}"
    r"|eyJ[\w-]{8,}\.[\w-]{8,}(?:\.[\w-]+)?)(?![\w-])"
)
PRIVATE_KEY = re.compile(r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----[\s\S]*?(?:-----END (?:[A-Z]+ )*PRIVATE KEY-----|\Z)")
ASSIGNED = re.compile(
    r"(?i)(?:secret|passw(?:or)?d|passwd|pwd|passphrase|token|api[_-]?key|access[_-]?key|auth)[\w-]{0,30}[\"']?\s{0,3}(?:=|:)\s{0,3}"
    r"(?:bearer\s+)?(?:\"([^\"\n]{4,200})\"|'([^'\n]{4,200})'|([^\s\"',;،)}\]]{4,200}))"
)
IN_URL = re.compile(r"(?i)\b[a-z][a-z0-9+]{2,20}://[^\s:/@]{0,60}:([^\s@/]{3,100})@")
SPOKEN = re.compile(
    r"(?i)(?:\b(?:pass(?:word|code|phrase)|pwd|pin|otp|cvv|cvc|(?:verification|security|access|login|one[- ]time|auth\w*|door|gate|entry) code"
    r"|secret (?:key|code|word))\b"
    r"|كلم[ةه] (?:ال)?(?:مرور|سر)|كلم[ةه] مرور|(?:ال)?رقم (?:ال)?سري|(?:ال)?رمز(?: (?:ال)?(?:تحقق|دخول|[أا]مان|سري|تفعيل|موقت|مؤقت|بوابة|باب)|(?! (?:ال)?[ء-ي]))"
    r"|(?:ال)?با?سو+رد|(?:ال)?باسو?ورد|(?:ال)?كود|(?:ال)?بن كود)"
)
SECRET_WORD = re.compile(r"\b\d{3}[ -]\d{3}\b|[A-Za-z0-9!@#$%^&*_+=~?./\\-]{3,64}")
PLACEHOLDER = re.compile(
    r"(?i)^(?:<.*|\$.*|\{.*|\[.*|%.*|process\.env.*|os\.(?:environ|getenv).*|env[.(].*|your[-_ ]?.*|x{3,}.*|\*{3,}|\.{3,}|example.*|change[-_]?me.*"
    r"|placeholder.*|none|null|true|false|undefined|string|str|required|optional|secret|password|token|[a-z_]+\(.*)$"
)
LONG_RANDOM = re.compile(r"(?<![A-Za-z0-9_/+.=-])[A-Za-z0-9_+/-]{24,}={0,2}(?![\w/+-])")
TYPED_PASSWORD = re.compile(r"(?<![A-Za-z0-9_/.@:#-])[A-Za-z0-9#!@$%^&*_+~-]{8,40}(?![\w/@=:]|\.\w)")
WIFI = re.compile(r"(?i)\bwi-?fi\b|واي ?فاي|الشبكة")
CODE = re.compile(r"(?i)(?<!error )(?<!status )(?<!zip )(?<!promo )(?<!course )(?<!discount )(?<!country )(?<!area )(?<!postal )\bcode\b(?: \w+)?(?: is| هو|:)? ?(\d{4,8})(?![\w]|[.,]\d)")
HASH_WORD = re.compile(r"(?i)(?:sha\d*|md5|hash|integrity|commit|checksum|digest|etag|uuid)\W{0,4}\w{0,8}\W{0,3}$")


def _secrets(t: str) -> Iterator[tuple[int, int]]:
    for p in (TOKENS, PRIVATE_KEY):
        yield from (m.span() for m in p.finditer(t))
    yield from (m.span(1) for m in IN_URL.finditer(t))
    for m in ASSIGNED.finditer(t):
        group = next(g for g in (1, 2, 3) if m.group(g))
        value = m.group(group)
        if not PLACEHOLDER.match(value) and not is_arabic(value):
            end = m.end(group)
            while group == 3 and t[end - 1] in ".:?!" and end - m.start(group) > 4:
                end -= 1
            yield m.start(group), end
    for m in SPOKEN.finditer(t):
        yield from _spoken(t, m.end())
    for m in TYPED_PASSWORD.finditer(t):
        if all(re.search(p, m.group()) for p in ("[a-z]", "[A-Z]", r"\d", "[#!@$%^&*]")):
            yield m.span()
    yield from (m.span(1) for m in CODE.finditer(t))
    for m in WIFI.finditer(t):  # the word "password" is often left out
        line = t[m.end() : m.end() + 50].split("\n")[0]
        for v in re.finditer(r"[A-Za-z0-9!@#$%^&*_-]{8,40}", line):
            if re.search(r"\d", v.group()) and re.search(r"[A-Za-z]", v.group()):
                yield m.end() + v.start(), m.end() + v.end()
                break
    for m in LONG_RANDOM.finditer(t):
        v = m.group()
        mixed = re.search(r"\d", v) and re.search(r"[a-z]", v) and re.search(r"[A-Z]", v)
        if mixed and entropy(v) > 3.7 and ("/" not in v or len(v) >= 40) and not HASH_WORD.search(t[max(0, m.start() - 24) : m.start()]):
            yield m.span()


def _spoken(t: str, at: int) -> Iterator[tuple[int, int]]:
    """ "The wifi password is ..." and its Arabic cousins: the first thing afterwards that looks like a password."""
    line = t[at : at + 60].split("\n")[0]
    for m in SECRET_WORD.finditer(line):
        value = m.group().rstrip(".?!") if not re.search(r"[!?]{1}$", m.group()) or not re.search(r"\d", m.group()) else m.group().rstrip(".?")
        if re.search(r"[.!?؟;]\s", line[: m.start()]):
            return
        if any(p.match(t, at + m.start()) for p in (SA_MOBILE, ODD_MOBILE, SA_LAND)):
            return  # "the code never reaches me on 05..."
        digits = sum(c.isdigit() for c in value)
        symbols = bool(re.search(r"[!@#$%^&*]", value))
        long_enough = len(value) >= 4 or (len(value) == 3 and re.match(r"(?i)\W*(?:is|:|=|هو)?\W*$", line[: m.start()]) is not None and digits == 3)
        if long_enough and (digits or symbols and re.search(r"\w", value)) and not PLACEHOLDER.match(value):
            if re.fullmatch(r"(?:19|20)\d\d|\d+[./-]\d+(?:[./-]\d+)?|v?\d+(?:\.\d+)+", value):
                continue
            yield at + m.start(), at + m.start() + len(value)
            return


# --- Numbers and addresses online ----------------------------------------------------------------------------------------
EMAIL = re.compile(r"(?<![A-Za-z0-9_.+-])[A-Za-z0-9][\w.+-]{0,63}@(?:[A-Za-z0-9-]{1,63}\.)+[A-Za-z]{2,24}(?![\w-])")
PUBLIC_MAIL = re.compile(r"(?i)^(?:no-?reply|git|.*\[bot\])@|@(?:users\.)?noreply\.|\.(?:png|jpe?g|gif|svg|webp|js|ts|css|py|json)$")
SA_IBAN = re.compile(r"(?i)(?<![A-Z0-9])SA(?:[ -]?\d){22}(?![A-Z0-9])")
IBAN = re.compile(r"(?i)(?<![A-Z0-9])[A-Z]{2}\d{2}(?:[ -]?[A-Z0-9]{4}){2,7}(?:[ -]?[A-Z0-9]{1,3})?(?![A-Z0-9])")
IBAN_WORD = re.compile(r"(?i)iban|[آاأ]يبان")
CARD = re.compile(r"(?<![A-Za-z0-9_.+-])[2-6]\d{3}(?:[ -]?\d){9,15}(?![\w]|[.-]\d)")
CARD_WORD = re.compile(r"(?i)\bcard|visa|mastercard|\bmada\b|بطاق|فيزا|مدى|ماستر")
SA_MOBILE = re.compile(r"(?<![A-Za-z0-9_.+-])(?:(?:\+|00)?[ ]?\(?966\)?[ -]?\(?0?\)?|0)5\d(?:[ .-]?\d){7}(?![\w]|[.-]\d)")
ODD_MOBILE = re.compile(r"(?<![A-Za-z0-9_.+-])05\d{1,2}(?:[ .-]\d{3,4}){2}(?![\w]|[.-]\d)")  # a digit too many or too few is still a phone
SA_LAND = re.compile(r"(?<![A-Za-z0-9_.+-])(?:(?:\+|00)966[ -]?|0)1[1-7](?:[ -]?\d){7}(?![\w]|[.-]\d)")
WORLD_PHONE = re.compile(r"(?<![A-Za-z0-9_.+-])(?:\+|00)[1-9]\d{0,2}[ .-]?(?:\(0?\d{1,4}\)[ .-]?)?\d{1,4}(?:[ .-]?\d{2,5}){1,4}(?![\w]|[.-]\d)")
US_PHONE = re.compile(r"(?<![A-Za-z0-9_.+-])(?:\(\d{3}\) ?|\d{3}[-. ])\d{3}[-. ]\d{4}(?![\w]|[.-]\d)")
PHONE_WORD = re.compile(r"(?i)phone|mobile|\bcell|\btel\b|\bcall\b|whats ?app|\btext me|\breach|جوال|هاتف|تلفون|اتصل|واتس|رقمي|رقمه|رقمها|موبايل|كلمني")
SOME_NUMBER = re.compile(r"(?<![A-Za-z0-9_.+/#-])\d(?:[ -]?\d){6,12}(?![\w]|[.,/-]\d)")
SA_ID = re.compile(r"(?<![A-Za-z0-9_.+/#-])[12](?:[ -]?\d){9}(?![\w]|[.-]\d)")
ID_WORD = re.compile(r"(?i)national.?id|iqama|\bid\b|identity|resident|passport|student (?:no|number)|employee (?:no|number)|جامعي|وظيفي|هوي|[إا]قام|سجل (?:ال)?مدني|سجله|سجلي")
ORDER_WORD = re.compile(
    r"(?i)order|invoice|track|shipment|ticket|reference|\bref\b|booking|serial|transaction|case (?:no|number)|item|sku|barcode|\bpo\b"
    r"|طلب|فاتور|شحن|تذكر|مرجع|حجز|معامل|عملي[ةه]|بلاغ|تتبع|منتج|تسلسل"
)
PASSPORT = re.compile(r"(?i)(?:passport|جواز)[^\n\d]{0,25}?\b([A-Z]{1,2}\d{6,8})\b")
HOME = re.compile(r"(?:[A-Za-z]:[\\/]{1,2}Users[\\/]{1,2}|/Users/|/home/)([^\\/\s\"'<>|:*?,;)\]}`$%{]{2,40})")
NOBODY = frozenset("user username users you your name me runner ubuntu root admin app node vscode public default shared test work build git".split())


def _digits(t: str) -> str:
    return re.sub(r"\D", "", t)


def _nearest_word(t: str, start: int, end: int) -> str:
    """Which kind of number the words around it promise. The closest one before it wins."""
    before = t[max(0, start - 45) : start]
    best, where = "", -1
    for name, pattern in (("id", ID_WORD), ("order", ORDER_WORD), ("phone", PHONE_WORD), ("card", CARD_WORD), ("iban", IBAN_WORD)):
        for m in pattern.finditer(before):
            if m.end() > where:
                best, where = name, m.end()
    if not best:
        after = t[end : end + 22]
        best = next((n for n, p in (("id", ID_WORD), ("phone", PHONE_WORD)) if p.search(after)), "")
    return best


def _numbers(t: str) -> Iterator[tuple[str, int, int]]:
    yield from (("email", *m.span()) for m in EMAIL.finditer(t) if not PUBLIC_MAIL.search(m.group()))
    yield from (("iban", *m.span()) for m in SA_IBAN.finditer(t))
    for m in IBAN.finditer(t):
        if iban_ok(m.group()) or (IBAN_WORD.search(t, max(0, m.start() - 40), m.start()) and re.search(r"\d{4}", m.group())):
            yield "iban", *m.span()
    for m in CARD.finditer(t):
        digits = _digits(m.group())
        if luhn(digits) or (len(digits) == 16 and _nearest_word(t, *m.span()) == "card"):
            yield "card", *m.span()
    for p in (SA_MOBILE, SA_LAND, ODD_MOBILE):
        yield from (("phone", *m.span()) for m in p.finditer(t))
    for m in SA_ID.finditer(t):
        near = _nearest_word(t, *m.span())
        if near == "id" or (luhn(_digits(m.group())) and near != "order"):
            yield "national_id", *m.span()
    yield from (("national_id", *m.span(1)) for m in PASSPORT.finditer(t))
    for m in WORLD_PHONE.finditer(t):
        if 8 <= len(_digits(m.group())) <= 15:
            yield "phone", *m.span()
    for m in US_PHONE.finditer(t):
        if _nearest_word(t, *m.span()) != "order":
            yield "phone", *m.span()
    for m in SOME_NUMBER.finditer(t):
        near = _nearest_word(t, *m.span())
        if near == "id" or (near == "phone" and not re.match(r"9200|800", _digits(m.group()))):
            yield "national_id" if near == "id" else "phone", *m.span()
    yield from (("username", *m.span(1)) for m in HOME.finditer(t) if m.group(1).lower() not in NOBODY)


# --- Places -------------------------------------------------------------------------------------------------------------
_AR = r"[ء-ي]+"
_HONOR = r"(?:الملك|الملكة|الأمير|الامير|الأميرة|الإمام|الامام|الشيخ|أبو|ابو|أبي|ابي|عبد|بن|ابن|أم|ام|بني|وادي|جبل|عين|بئر|دار|باب|ذات|خالد|عمر|عثمان|علي|طارق|سعد|زيد|صلاح)"
_STREET_NAME = rf"(?:رقم )?(?:\d+|(?:{_HONOR} )*{_AR}(?: بن {_AR}(?: {_AR})?)?)"
NOT_ROAD = r"(?!الع?ودة|العودة|البحث|الخط[أا]|البريد|التطبيق|الموقع|البنك|المطار|السفر|واحد|طويل|ال?عام)"
NUM = r"(?:رقم ?)?\d+[A-Za-zأ-ي]?(?![\w])"
STRONG_AR = [
    re.compile(rf"(?<![ء-ي])(?:[وف]?[بل]?)(حي (?=ال|\d|الأ|[أ-ي]+(?: ال|[،,])){_AR}(?: (?:الشرقي|الغربي|الشمالي|الجنوبي)[ةه]?)?)"),
    re.compile(rf"(?<![ء-ي])[وف]?[بل]?((?:ال)?(?:شقة|شقه|فيلا|فلة|عمارة|عماره|منزل رقم|بيت رقم|مبنى|وحدة رقم|بلوك|بناية|برج(?= {NUM})) {NUM})"),
    re.compile(r"(?<![ء-ي])((?:ص ?\. ?ب\.?|صندوق (?:ال)?بريد|(?:ال)?رمز (?:ال)?بريدي)(?: هو| رقم)?[ :]{0,3}\d{3,6})"),
]
STREET_AR = re.compile(rf"(?<![ء-ي])[وف]?[بل]?((?:شارع|طريق|ممر|مجمع) {NOT_ROAD}{_STREET_NAME})")
WEAK_AR = re.compile(rf"(?<![ء-ي])[وف]?[بل]?((?:(?:ال)?دور|(?:ال)?طابق|مكتب|غرفة|غرفه|برج|قطعة|وحدة|مدخل|منزل|بيت|رقم|خلف|بجوار|مقابل|قرب|مستودع|محل|صالة) (?:{NUM}|(?:ال)?(?:[أا]رضي|[أا]ول|ثاني|ثالث|رابع|خامس|سادس|سابع|ثامن))|(?:ال)?(?:مبنى|بوابة|بلوك) [أ-ي](?![ء-ي])|(?:عمارة|عماره|برج|مجمع|مبنى|سكن) ال[ء-ي]+)")
_CAP = r"(?:[A-Z][\w'.-]*|\d{1,3}(?:st|nd|rd|th))"
_KIND = r"(?:Street|St\.?|Road|Rd\.?|Avenue|Ave\.?|Lane|Ln\.?|Drive|Boulevard|Blvd\.?|Court|Ct\.?|Way|Close|Place|Square|Terrace|Crescent|Highway|Hwy|Gardens|Grove|Row|Mews|Walk|Heights|Gate|View|Hill|Quay|Rise|Parade|Circle|Loop|Alley)"
STRONG_EN = [
    re.compile(rf"\b\d{{1,5}}[A-Za-z]?,? (?:{_CAP} ){{1,4}}{_KIND}(?![\w])"),
    re.compile(r"(?i)\b(?:flat|apt\.?|apartment|villa|building|bldg\.?|house|unit|suite)\s?(?:no\.?|number|#)?\s?\d+[A-Za-z]?\b"),
    re.compile(r"(?i)\bP\.? ?O\.? ?Box:?\s?(?:no\.? ?)?\d+"),
    re.compile(r"\b(?:Al[ -]?)?[A-Z][a-z]+ (?:District|Dist\.|Neighborhood|Neighbourhood|Compound|[Dd]istrict|[Nn]eighbou?rhood)\b"),
    re.compile(r"(?i)\b(?:postal code|post ?code|zip(?: code)?)\s?(?:is|:)?\s?\d{5}(?:-\d{4})?\b"),
    re.compile(r"\bStreet \d{1,4}\b"),
    re.compile(r"\b\d{1,4},? (?:[Rr]ue|[Aa]venue|[Vv]ia|[Cc]alle|[Bb]oulevard) (?:(?:de|des|du|la|le|del|della|al|el) ){0,2}[A-Z]\w+"),
    re.compile(r"\b[A-Z]{1,2}\d[\dA-Z]? \d[A-Z]{2}\b"),
    re.compile(r"\b(?:hayy?|Hayy?) [Aa]l[ -]?\w+"),
]
STREET_EN = re.compile(rf"\b(?:{_CAP} ){{1,4}}(?:Street|St\.|Road|Rd\.?|Avenue|Ave\.?|Lane|Boulevard|Blvd\.?)(?![\w])")
WEAK_EN = re.compile(r"(?i)\b(?-i:(?:[A-Z][a-z]+ ){1,3}(?:Center|Centre|Towers?|Plaza|Building|Mall|Residences?|Complex|Industrial (?:City|Area)))\b|\b(?:warehouse|hall|shop|lane|road|floor|room|block|tower|gate|level|office|building|villa)\s?(?:no\.?|#)?\s?(?:\d+[A-Z]?|[A-Z])\b|\b\d{1,2}(?:st|nd|rd|th) floor\b|\b(?-i:Al[ -][A-Z][a-z]+)\b")
CITY_CODE = re.compile(r"(?i)(?:riyadh|jeddah|dammam|khobar|makkah|mecca|madinah|medina|dhahran|jubail|taif|abha|tabuk|buraidah|hail|jazan|الرياض|جدة|جده|الدمام|الخبر|مكة|المدينة|الظهران|الجبيل|الطائف|أبها|ابها|تبوك|بريدة|حائل|جازان)[ ,،-]{1,3}(\d{5}(?:-\d{4})?)(?!\d)")
SHORT_ADDRESS = re.compile(r"(?<![A-Za-z0-9_])[A-Z]{4} ?\d{4}(?![\w])")
SHORT_WORD = re.compile(r"(?i)deliver|\bdrop\b|pick ?up|location|توصيل|موقع|سكن|عنوان|address|الوطني")
BETWEEN = re.compile(r"[\s،,.–/-]{0,4}(?:و|في |رقم )?")
PUBLIC_ROAD = re.compile(r"الملك|الأمير|الامير|King |Prince ")


def _places(t: str) -> Iterator[tuple[int, int]]:
    strong = [m.span(m.lastindex or 0) for p in STRONG_AR + STRONG_EN for m in p.finditer(t)]
    strong += [m.span(1) for m in CITY_CODE.finditer(t)]
    strong += [m.span() for m in SHORT_ADDRESS.finditer(t) if SHORT_WORD.search(t, max(0, m.start() - 45), m.start())]
    weak = [m.span(1) for m in WEAK_AR.finditer(t)] + [m.span() for m in WEAK_EN.finditer(t)]
    for m, span in [(m, m.span(1)) for m in STREET_AR.finditer(t)] + [(m, m.span()) for m in STREET_EN.finditer(t)]:
        # A big road on its own is a public place. With a number or a district it is somebody's address.
        (weak if PUBLIC_ROAD.search(m.group()) else strong).append(span)
    weak += [m.span() for m in re.finditer(r"(?<![A-Za-z0-9_.])\d{1,5}(?:-\d{4})?(?!\w|[.:/,]\d)", t)]  # house or postal number beside a place
    pieces = sorted([(a, b, True) for a, b in strong] + [(a, b, False) for a, b in weak])
    group: list[tuple[int, int, bool]] = []
    end = 0
    for piece in [*pieces, (len(t) + 99, len(t) + 99, False)]:
        if group and piece[0] > end and (piece[0] > len(t) or not BETWEEN.fullmatch(t[end : piece[0]]) or "\n\n" in t[end : piece[0]]):
            wordy = [g for g in group if re.search(r"[^\W\d]", t[g[0] : g[1]])]
            if any(g[2] for g in group) or len(wordy) >= 2:
                yield group[0][0], end
            group, end = [], 0
        group.append(piece)
        end = max(end, piece[1])


def find(source: str, seen: frozenset[str] = frozenset()) -> list[Found]:
    """Everything worth hiding, in order, never overlapping. Earlier detectors win."""
    folded = fold(source)
    t = folded.text
    found: list[Found] = []
    taken = bytearray(len(t))

    def take(kind: str, a: int, b: int, part: Part | None = None) -> None:
        while a < b and t[a].isspace():
            a += 1
        while b > a and t[b - 1].isspace():
            b -= 1
        if a < b and not any(taken[a:b]):
            taken[a:b] = b"\1" * (b - a)
            found.append(Found(kind, *folded.span(a, b), t[a:b], part))

    for a, b in _secrets(t):
        take("secret", a, b)
    for kind, a, b in _numbers(t):
        take(kind, a, b)
    for a, b in _places(t):
        take("address", a, b)
    for part in find_names(t, seen):
        take("person", part.start, part.end, part)
    return sorted(found, key=lambda f: f.start)


__all__ = ["Folded", "Found", "find"]
