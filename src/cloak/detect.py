"""What to hide. A false alarm costs little, because the real value comes back in the answer. A miss cannot be undone."""
from __future__ import annotations

import ipaddress
import math
import re
from collections.abc import Iterator
from typing import NamedTuple

from .names import LOWER_WORDS, Part, find_names, lexicon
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
    r"|whsec_[\w+/=-]{16,}|\d{8,10}:[\w-]{30,}|GOCSPX-[\w-]{16,}|ya29\.[\w-]{20,}|shp(?:at|ss|ca|pa)_[A-Fa-f0-9]{24,}|dop_v1_\w{30,}|pypi-[\w-]{30,}|xapp-[\w-]{20,}|hv[sb]\.[\w-]{20,}"
    r"|AC[0-9a-f]{32}|EAA[A-Za-z0-9]{40,}|sq0[a-z]{3}-[\w-]{20,}|key-[0-9a-f]{32}|dckr_pat_[\w-]{20,}|AGE-SECRET-KEY-\w{40,}"
    r"|eyJ[\w-]{8,}\.[\w-]{8,}(?:\.[\w-]+)?)(?![\w-])"
)
PRIVATE_KEY = re.compile(r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----[\s\S]*?(?:-----END (?:[A-Z]+ )*PRIVATE KEY-----|\Z)")
ASSIGNED = re.compile(
    r"(?i)(?:secret|passw(?:or)?d|passwd|pwd|passphrase|token|api[_-]?key|access[_-]?key|auth)[\w-]{0,30}[\"']?\s{0,3}(?:=|:)\s{0,3}"
    r"(?:(?:bearer|basic|token|digest)\s+)?(?:\"([^\"\n]{4,200})\"|'([^'\n]{4,200})'|([^\s\"',;،)}\]]{4,200}))"
)
# Any "prefix_random" key, also from a service that is not on the list above.
PREFIXED = re.compile(r"(?<![\w./+-])(?!sha\d|md5)[A-Za-z][A-Za-z0-9]{1,11}(?:[_-][A-Za-z0-9]{1,10}){0,3}[_-](?P<key>[A-Za-z0-9]{16,})(?![\w/+]|-\w)")
KEY_WORD = re.compile(  # "with secret ...", "the token is ...", "مفتاح الـ API ..."
    r"(?i)(?:\b(?:secret|token|(?:api|access|private|signing|encryption|licen[cs]e|recovery|webhook|bot|service)[ _-]?keys?|(?<!or )(?<!foreign )(?<!primary )key|credentials?|bearer)\b"
    r"|(?:ال)?مفتاح|(?:ال)?توكن|(?:ال)?سيكرت)[^\n]{0,40}?(?<![\w./:@+=-])(?P<key>[A-Za-z0-9][\w+/.~-]{11,}={0,2})(?!=)"
)
PASS_ASSIGNED = re.compile(  # wifi_pass = "...", DB_PW=..., "pin": 5512
    r"(?i)(?:(?<![a-z])[\w-]{0,30}[_-](?:pass|pw|pin|psk|cred)|(?<![\w-])(?:pass|pw|psk))[\"']?\s{0,3}[=:]\s{0,3}(?P<quote>[\"'])?(?P<key>(?(quote)[^\"'\n]{4,80}|[^\s\"',;،)}\]]{4,80}))"
)
PASS_WORDS = re.compile(r"(?i)\b(?:pass ?phrase|seed phrase|recovery phrase|secret phrase|mnemonic)(?: is|:| =)\s{0,2}[\"'`]?(?P<key>[a-z]{2,12}(?:[ -][a-z]{2,12}){3,24})(?=[\"'`.,;\n]|$)|\bpw(?:d)?(?: is|:| =)\s{0,2}(?=[^\s,;]*[\d!@#$%])(?P<short>[^\s,;]{5,40})")
LOGIN_PAIR = re.compile(r"(?i)(?:\b(?:router|login|credentials|creds|user/pass(?:word)?|username/password)|راوتر|يوزر|دخول)[\s:=]{1,3}(?P<user>[a-z][\w.-]{2,30}) ?/ ?(?P<key>[^\s/،,;]{5,40})(?![\w/])")
ALARM_IS = re.compile(r"(?i)(?:\b(?:alarm|gate|safe|door|locker|garage|keypad|garden|lobby|elevator|lift|storage|padlock|other one|second one)(?:'s| is| one is|:)|(?<![ء-ي])[وف]?(?:ال)?(?:باب|بواب[ةه]|خزن[ةه]|[إا]نذار|قفل|كراج|مستودع|مصعد|دولاب)(?: ال[ء-ي]+)?(?: هو| هي|:)?) (?P<key>\d{4,8}[#*]?)(?![\w.,/-]\d|\w)")
NUMBERED_TOKEN = re.compile(r"(?<![\w.-])[A-Za-z]{2,10}[_-]\d{6,12}:[\w-]{10,}(?![\w-])")  # a bot token: a number, a colon, a key
KEY_PREFIX = re.compile(r"(?<![\w./+-])(?:tok|token|key|pat|api|sec|secret|auth|access|refresh|live|prod|bot)(?:[_-][a-z]{2,8}){0,2}[_-](?P<key>[a-z0-9]{16,}|[A-Z0-9]{16,})(?![\w/+-])")
ENV = re.compile(r"(?m)(?:^|\s)(?:export |set |\$env:)?(?P<name>[A-Z][A-Z0-9_]{3,40})\s?=\s?[\"']?(?P<key>[\w+/=.~-]{16,})")
# "رمز" is a code of any kind; after it, these words mean one that is no secret: post, product, course, discount, error, country...
NOT_SECRET = r"(?!(?:ال)?(?:بريد|منتج|مقرر|ماد[ةه]|خصم|خط[أا]|حال[ةه]|دول[ةه]|مدين[ةه]|مشروع|شعب[ةه]|طلب|حجز|قسم|فرع|سهم|تداول|كوبون|تخفيض|موديل|قطع[ةه]|صنف|رحل[ةه]|جهاز|منطق[ةه]|برنامج|برمج|مصدر|جديد|قديم))"
ASKED = re.compile(r"(?i)\b(?:password|passcode|pass|pwd|pin|otp|(?:wifi|wi-fi|gate|door|alarm|login|safe) code|the code)\b|(?:ال)?با?سو+رد|(?:ال)?باسو?ورد|(?<![ء-ي])(?:ال)?باس(?![ء-ي])|كلم[ةه] (?:ال)?(?:مرور|سر)|(?:ال)?رقم (?:ال)?سري|(?<![ء-ي])(?:ال)?(?:رمز|كود)(?![ء-ي])(?! " + NOT_SECRET[3:-1] + ")")
REPLY = re.compile(  # how the next message in a chat starts: a time, who writes, "it is"
    r"(?i)^(?:[\[\d/.,: ؛-]{1,26}(?:[ap]m|[صم])?[\]\s-]{1,4})?(?:[^\W\d][^:\n]{0,28}:\s*)?(?:(?:it'?s|its|it is|here|sure|yes|yep|ok(?:ay)?|هو|هي|تفضل[يو]?|سجل|خذ|اكتب|ايه|اي|نعم|طيب)[\s,،:]+){0,3}"
    r"(?P<code>[A-Za-z0-9!@#$%^&*_+=~?.-]{4,40})(?=\s*(?:$|\n|[،,.؟?!]?\s))"
)
IN_URL = re.compile(r"(?i)\b[a-z][a-z0-9+]{2,20}://[^\s:/@]{0,60}:([^\s@/]{3,100})@")
GATE_CODE = re.compile(r"(?:رقم|رمز|كود) [ء-ي]+ (?:ال)?(?:سري|خاص)[ةه]?(?: هو)?[ :]{1,2}(?P<code>\d{3,8})(?![\w.-])")  # "the gate's secret number"
SPOKEN = re.compile(
    r"(?i)(?:\b(?:pass(?:word|code|phrase)|pass(?= (?:is|for|to|on|of|now|:|-))|pwd|pin|otp|cvv|cvc|(?:verification|security|access|login|one[- ]time|auth\w*|door|gate|entry) code"
    r"|secret (?:key|code|word))\b"
    r"|\b(?:safe|vault|locker|padlock|alarm|unlock|lock) (?:code|combo|combination|number)|\bcomb(?:o|ination)\b"
    r"|كلم[ةه] (?:ال)?(?:مرور|سر)|كلم[ةه] مرور|(?:ال)?رقم(?:ي|ه|ها|ك)? (?:ال)?سري|(?:ال)?رقم (?:ال)?(?:خزن[ةه]|قفل)"
    rf"|(?:ال)?(?:رمز|كود|شفر[ةه])(?:ي|ه|ها|ك)?(?: {NOT_SECRET}(?:ال)?[ء-ي]+|(?! (?:ال)?[ء-ي]))"
    r"|(?:ال)?با?سو+رد|(?:ال)?باسو?ورد|(?<![ء-ي])(?:ال)?باس(?![ء-ي])|(?:ال)?بن كود|(?:ال|حق )بن(?= \d{4}(?!\d))|قفل (?:ال)?(?:جوال|خزن|باب|شاش|لابتوب|[آا]يفون|شنط)[ء-ي]*)"
)
COMBO = re.compile(r"(?i)\b(?:safe|vault|locker|padlock|lock|combo|combination)\b[ :=]*(?:is|was)?[ :=]*(\d{1,2}(?:[- ]\d{1,2}){2,3}|\d{4,8})(?![\w-]|[.,/]\d)")
DIAL = re.compile(r"(?i)(?:يسار|يمين|\bleft|\bright)\s{0,2}(\d{1,2})(?!\d)")
DIAL_ROW = re.compile(r"(?<![\w/.-])\d{1,2}-\d{1,2}-\d{1,2}(?![\w/-]|\.\d)")
DIAL_WORD = re.compile(r"(?i)\b(?:safe|combo|combination|vault)\b|خزن[ةه]|شفر[ةه]")
KEYPAD = re.compile(r"(?<![\w*#])#?(?P<code>\d{3,8}[*#])(?![\w*#])")  # "2580*" at a gate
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


RECOVERY = re.compile(r"(?i)\b(?:backup|recovery|one[- ]time|emergency|scratch) (?:codes?|keys?)\b|(?:رموز|[أا]كواد|رمز|كود) (?:ال)?(?:[اإ]?حتياطي[ةه]?|نسخ|طوار[ئي]|[اإ]?سترداد|[اإ]?ستعاد[ةه])")
RECOVERY_CODE = re.compile(r"(?<![\w-])(?:[A-Za-z0-9]{4,6}(?:-[A-Za-z0-9]{4,6}){1,7}|\d{4} \d{4}|\d{6,10}|(?=[a-z]*\d)(?=\d*[A-Za-z])[A-Za-z0-9]{8,14})(?![\w-])")
SEED = re.compile(r"(?i)\b(?:seed|recovery|mnemonic|wallet|backup) (?:phrase|words)\b[^\n:]{0,30}[:\s]\s{0,3}(?P<words>(?:\d{1,2}[.)] ?)?[a-z]{3,8}(?:[ ,\n]{1,3}(?:\d{1,2}[.)] ?)?[a-z]{3,8}){11,23})(?![a-z])")
LICENCE = re.compile(r"(?<![\w-])(?:\d{6}(?:-\d{6}){7}|(?=[A-Z-]*\d)[A-Z0-9]{5}(?:-[A-Z0-9]{5}){4})(?![\w-])")  # a disk recovery key, a product key
ARABIC_PASSWORD = re.compile(r"(?:كلم[ةه] (?:ال)?(?:مرور|سر)|با?سو+رد|باسو?ورد|(?<![ء-ي])(?:ال)?باس(?![ء-ي])|(?:ال)?رقم (?:ال)?سري)[^\n:=]{0,25}[:=] ?(?P<key>[ء-ي]{2,}[\d@#!_.*-]+[\w@#!_.*-]*)")


QUOTED = re.compile(  # passphrase "copper kettle 9 moons"
    r"(?i)(?:\bpass(?:phrase|word|code)\b|كلم[ةه] (?:ال)?(?:مرور|سر)|عبار[ةه] (?:ال)?(?:مرور|سر)|با?سو+رد)(?:\s?[:=]\s?| (?:is|was|هي|هو|كانت|صارت)?:? ?)[\"“«'](?P<key>(?!\s)[^\"”»'\n]{4,80})[\"”»']"
)
URL_KEY = re.compile(r"(?i)[?&](?:key|sig|signature|auth|session|sid|pwd|otp)=(?P<key>[\w.~%+/-]{8,})")
FOUND_IT = re.compile(  # "I forgot the safe code. No, found it: 1234"
    r"(?i)(?:لقيته|لقيتها|تذكرته|تذكرتها|طلع|طلعت|صار|صارت|غيرته|غيرتها|\bfound (?:it|them)|\bremember(?:ed)? it|\bit(?:'s| is| was)|\b(?:current|new|old|latest|temporary) one(?: is|'s)?|\b(?:changed|set|reset) it)(?: (?:to|now|الحين|الى|إلى|على))?\s?[:=،,-]?\s?(?P<code>[A-Za-z0-9!@#$%^&*_+~-]{4,40})(?![\w:/])"
)
GROUPED = re.compile(r"(?<![\w./-])[A-Za-z0-9]{3,6}(?:-[A-Za-z0-9]{3,6}){2,7}(?![\w/-]|\.\w)")
JUMBLED = re.compile(r"(?<![\w./=&?%+@#-])[A-Za-z0-9]{12,23}(?![\w/=@-]|\.\w)")


def _jumbled(v: str) -> bool:
    """Small letters, capitals and digits that change places all the time. No word or product name looks like that."""
    kinds = ["d" if c.isdigit() else "u" if c.isupper() else "l" for c in v if c.isalnum()]
    return {"d", "u", "l"} <= set(kinds) and sum(a != b for a, b in zip(kinds, kinds[1:], strict=False)) >= 7 and not re.search("[a-z]{4}", v)


def _random(v: str) -> bool:
    """Does it look drawn by a machine? Digits among letters, no long word, not a date, version, path or file."""
    if sum(c.isdigit() for c in v) < 2 or sum(c.isalpha() for c in v) < 3 or PLACEHOLDER.match(v) or entropy(v) < 3.1:
        return False
    return not re.search(r"[a-z]{7}|^\d{4}-\d\d|^v?\d+\.\d|\.[a-z]{2,4}$|^[A-Z]{2,5}-?\d{2,}$", v) and v.count("/") <= max(1, len(v) // 12)


def _keys(t: str) -> Iterator[tuple[int, int]]:
    def hashed(at: int) -> bool:
        return HASH_WORD.search(t[max(0, at - 24) : at]) is not None

    for m in PREFIXED.finditer(t):
        v = m.group("key")
        if re.search(r"\d", v) and re.search("[a-z]", v) and re.search("[A-Z]", v) and entropy(v) > 3.2 and not hashed(m.start()):
            yield m.span()
    for m in KEY_WORD.finditer(t):
        v = m.group("key").rstrip(".=" if "/" not in m.group("key") else ".")
        if _random(v) and not hashed(m.start("key")):
            end = m.end("key") - (len(m.group("key")) - len(m.group("key").rstrip(".")))
            yield m.start("key"), end
    yield from (m.span("key") for m in LOGIN_PAIR.finditer(t) if re.search(r"[\d!@#$%^&*]", m.group("key")))
    if ASKED.search(t):
        yield from (m.span("key") for m in ALARM_IS.finditer(t))
    yield from (m.span() for m in NUMBERED_TOKEN.finditer(t))
    yield from (m.span() for m in KEY_PREFIX.finditer(t) if len(re.findall(r"\d", m.group("key"))) > 2 and re.search("[A-Za-z]", m.group("key")) and not hashed(m.start()))
    for m in PASS_ASSIGNED.finditer(t):
        if re.search(r"[\d!@#$%^&*]", m.group("key")) and not PLACEHOLDER.match(m.group("key")) and not is_arabic(m.group("key")) and not re.fullmatch(r"\d+(?:[.,]\d+)?%?|\d+/\d+", m.group("key")[:-1] if m.group("key")[-1] in ".," else m.group("key")) or re.search(r"(?i)pin|pw", t[m.start() : m.start("key")]) and re.fullmatch(r"\d{4,8}", m.group("key")):
            yield m.start("key"), m.end("key") - (m.group("quote") is None and m.group("key")[-1] in ".?!")
    for p in (GROUPED, JUMBLED):
        yield from (m.span() for m in p.finditer(t) if _jumbled(m.group()) and not hashed(m.start()))
    for asked in ASKED.finditer(t):
        found = FOUND_IT.search(t, asked.end(), min(len(t), asked.end() + 90))
        if found and "\n\n" not in t[asked.end() : found.start()]:
            v = found.group("code")
            if re.fullmatch(r"\d{4,8}", v) and not re.fullmatch(r"20[12]\d", v) or len(v) >= 6 and re.search(r"\d", v) and re.search("[A-Za-z]", v):
                yield found.span("code")
    yield from (m.span("key") for m in QUOTED.finditer(t) if not PLACEHOLDER.match(m.group("key")))
    yield from (m.span("key") for m in URL_KEY.finditer(t) if re.search(r"\d", m.group("key")) and not PLACEHOLDER.match(m.group("key")))
    yield from (m.span() for m in LICENCE.finditer(t))
    yield from (m.span("words") for m in SEED.finditer(t))
    yield from (m.span("key") for m in ARABIC_PASSWORD.finditer(t))
    for w in RECOVERY.finditer(t):
        end = t.find("\n\n", w.end())
        near = t[w.end() : min(w.end() + 400, end if end > 0 else len(t))]
        yield from ((w.end() + m.start(), w.end() + m.end()) for m in RECOVERY_CODE.finditer(near) if re.search(r"\d", m.group()) and not re.match(r"(?:19|20)\d\d-", m.group()))
    for m in ENV.finditer(t):
        if _random(m.group("key")) and not re.search("SHA|HASH|COMMIT|DIGEST|CHECKSUM|VERSION|TAG|PATH|DATE", m.group("name")):
            yield m.span("key")


def _replies(t: str) -> Iterator[tuple[int, int]]:
    """Somebody asks for the password. The next lines are the answer, without the word."""
    lines, at = [], 0
    for line in t.split("\n"):
        lines.append((at, line))
        at += len(line) + 1
    for i, (_, line) in enumerate(lines):
        if not ASKED.search(line):
            continue
        for start, after in lines[i + 1 : i + 3]:
            m = REPLY.match(after)
            if not m:
                continue
            v, rest = m.group("code").rstrip(".?!") if re.fullmatch(r"[\w-]+[.?!]", m.group("code")) else m.group("code"), after[m.end() :].strip(" .،,!؟?")
            number = re.fullmatch(r"\d{4,8}", v) and not re.fullmatch(r"(?:19|20)\d\d", v) and len(rest) < 25
            word = len(v) >= 6 and re.search(r"\d", v) and re.search("[A-Za-z]", v) and not re.search(r"@\w+\.|^\d+(?:am|pm|st|nd|rd|th|k|kg|km|gb)$", v, re.I)
            if number or (word and not PLACEHOLDER.match(v)):
                yield start + m.start("code"), start + m.start("code") + len(v)
                break


def _secrets(t: str) -> Iterator[tuple[int, int]]:
    yield from (m.span(m.lastgroup) for m in PASS_WORDS.finditer(t))
    for p in (TOKENS, PRIVATE_KEY):
        yield from (m.span() for m in p.finditer(t))
    yield from (m.span(1) for m in IN_URL.finditer(t))
    for m in ASSIGNED.finditer(t):
        group = next(g for g in (1, 2, 3) if m.group(g))
        value = m.group(group)
        counted = value.isdigit() and re.match(r"(?i)[\w-]*tokens", m.group())  # max_tokens=4096
        if not PLACEHOLDER.match(value) and not is_arabic(value) and not counted:
            end = m.end(group)
            while group == 3 and t[end - 1] in ".:?!" and end - m.start(group) > 4:
                end -= 1
            yield m.start(group), end
    yield from (m.span("code") for m in GATE_CODE.finditer(t))
    for m in SPOKEN.finditer(t):
        yield from _spoken(t, m.end())
    for m in TYPED_PASSWORD.finditer(t):
        if all(re.search(p, m.group()) for p in ("[a-z]", "[A-Z]", r"\d", "[#!@$%^&*]")):
            yield m.span()
    yield from (m.span(1) for m in CODE.finditer(t))
    yield from (m.span(1) for m in COMBO.finditer(t) if not re.fullmatch(r"(?:19|20)\d\d", m.group(1)))
    yield from (m.span("code") for m in KEYPAD.finditer(t))
    yield from (m.span() for m in DIAL_ROW.finditer(t) if DIAL_WORD.search(t, max(0, m.start() - 30), m.start()))
    turns = list(DIAL.finditer(t))
    if len(turns) > 1 and DIAL_WORD.search(t):
        yield from (m.span(1) for m in turns)
    yield from _keys(t)
    yield from _replies(t)
    for m in WIFI.finditer(t):  # the word "password" is often left out
        line = t[m.end() : m.end() + 50].split("\n")[0]
        for v in re.finditer(r"[A-Za-z0-9!@#$%^&*_-]{8,40}", line):
            if re.search(r"\d", v.group()) and re.search(r"[A-Za-z]", v.group()):
                yield m.end() + v.start(), m.end() + v.end()
                break
    for m in LONG_RANDOM.finditer(t):
        v = m.group()
        mixed = re.search(r"\d", v) and re.search(r"[a-z]", v) and re.search(r"[A-Z]", v)
        if mixed and entropy(v) > 3.7 and ("/" not in v or len(v) >= 40 or (len(v) >= 32 and _random(v))) and not HASH_WORD.search(t[max(0, m.start() - 24) : m.start()]):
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
        if re.search(r"(?i)\b(?:port|منفذ) ?$", line[: m.start()]):
            continue
        digits = sum(c.isdigit() for c in value)
        symbols = bool(re.search(r"[!@#$%^&*]", value))
        long_enough = len(value) >= 4 or (len(value) == 3 and re.match(r"(?i)\W*(?:is|:|=|هو)?\W*$", line[: m.start()]) is not None and digits == 3)
        if long_enough and (digits or symbols and re.search(r"\w", value)) and not PLACEHOLDER.match(value):
            year = re.fullmatch(r"(?:19|20)\d\d", value) and re.search(r"(?i)(?:\b(?:in|since|from|of|by|for|until|before|after)|عام|سن[ةه]|منذ|في|من|قبل|بعد)\s*$", line[: m.start()])
            if year or re.fullmatch(r"\d+[./]\d+(?:[./-]\d+)?|\d{1,2}-\d+(?:-\d+)?|\d{4}-\d\d?-\d\d?|v?\d+(?:\.\d+)+", value):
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
LOCAL_PHONE = re.compile(  # numbers as people write them at home: Britain, Egypt, Jordan, Turkey, the Philippines, India
    r"(?<![A-Za-z0-9_.+/#-])(?:\(0\d{2,4}\)[ -]?\d{3,4}[ -]?\d{3,4}|0\d{2,4}[ -]\d{3,4}[ -]?\d{3,4}(?:[ -]\d{2,4})?"
    r"|0(?:1[0125]\d{8}|7\d{8,9}|6\d{8}|[59]\d{9})|[6-9]\d{4} \d{5})(?![\w]|[.,/-]\d)"
)
TOLL_FREE = re.compile(r"^(?:\+?1)?(?:8(?:00|88|77|66|55|44|33)|0800|0808|9200)")
EXTENSION = re.compile(r"(?i)[ ,،]{0,2}(?:\(?\b(?:ext\.?|extension|x)\s?|تحويل[ةه] )(?:رقم )?\d{2,5}\)?")
PHONE_WORD = re.compile(r"(?i)phone|mobile|\bcell|\btel\b|\bcall\b|whats ?app|\btext me|\breach|جوال|هاتف|تلفون|اتصل|واتس|رقمي|رقمه|رقمها|موبايل|كلمني")
_DIGIT_AR = r"(?:صفر|واحد|[اإ]?ثنين|اثنان|[أا]ثنين|ثلاث[ةه]|[أا]ربع[ةه]|خمس[ةه]|ست[ةه]|سبع[ةه]|ثماني[ةه]|ثمني[ةه]|تسع[ةه])"
_DIGIT_EN = r"(?:zero|oh|one|two|three|four|five|six|seven|eight|nine|double|triple)"
IN_WORDS = re.compile(rf"(?i)(?<![\w])(?:{_DIGIT_AR}(?:[ ،,-]{{1,2}}(?:و)?{_DIGIT_AR}){{6,14}}|{_DIGIT_EN}(?:[ ,-]{{1,2}}{_DIGIT_EN}){{6,14}})(?![\w])")  # "zero five five ..."
USER = re.compile(r"(?i)(?:\buser ?name|\blog ?in|\buser(?: ?id)?|(?:ال)?يوزر(?: ?نيم)?|اسم (?:ال)?مستخدم)\"?(?: is| هو)?\s?[:= ]\s?[\"']?(?P<name>[A-Za-z](?=[\w.-]*[\d._])[\w.-]{3,30})(?![\w@(])")
SOME_NUMBER = re.compile(r"(?<![A-Za-z0-9_.+/#-])\d(?:[ -]?\d){6,12}(?![\w]|[.,/-]\d)")
SA_ID = re.compile(r"(?<![A-Za-z0-9_.+/#-])[12](?:[ -]?\d){9}(?![\w]|[.-]\d)")
ID_WORD = re.compile(r"(?i)national.?id|iqama|\bid\b|identity|resident|passport|student (?:no|number)|employee (?:no|number)|جامعي|وظيفي|هوي|[إا]قام|سجل (?:ال)?مدني|سجله|سجلي")
ORDER_WORD = re.compile(
    r"(?i)order|invoice|track|shipment|ticket|reference|\bref\b|booking|serial|transaction|case (?:no|number)|item|sku|barcode|\bpo\b"
    r"|طلب|فاتور|شحن|تذكر|مرجع|حجز|معامل|عملي[ةه]|بلاغ|تتبع|منتج|تسلسل"
)
SOCIAL = re.compile(r"(?i)\b(?:ssn|social security)\b[^\n\d]{0,20}?(\d{3}-?\d{2}-?\d{4})(?![\w-])")
BANK_ACCOUNT = re.compile(r"(?i)(?:\b(?:bank )?(?:account|acct|a/c)(?: (?:no\.?|number|is))+|(?:ال)?حساب(?:ي|ه|ها|ك)?(?![ء-ي])[^\n\d]{0,28}?رقم(?:ه|ها|ي)?|رقم (?:ال)?حساب(?:ي|ه|ها|ك)?|(?<![ء-ي])[لبو]?(?:ال)?حساب(?:ي|ه|ها|ك)?)[^\n\w]{0,4}(?:هو |في [ء-ي ]{2,16}[: ]{1,2})?(\d{10,18})(?!\w)")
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


def _with_extension(t: str, m: re.Match[str]) -> tuple[int, int]:
    more = EXTENSION.match(t, m.end())
    return m.start(), more.end() if more else m.end()


def _numbers(t: str) -> Iterator[tuple[str, int, int]]:
    yield from (("email", *m.span()) for m in EMAIL.finditer(t) if not PUBLIC_MAIL.search(m.group()))
    yield from (("iban", *m.span()) for m in SA_IBAN.finditer(t))
    yield from (("iban", *m.span(1)) for m in BANK_ACCOUNT.finditer(t))
    for m in IBAN.finditer(t):
        if iban_ok(m.group()) or (IBAN_WORD.search(t, max(0, m.start() - 40), m.start()) and re.search(r"\d{4}", m.group())):
            yield "iban", *m.span()
    for m in CARD.finditer(t):
        digits = _digits(m.group())
        if luhn(digits) or (len(digits) == 16 and _nearest_word(t, *m.span()) == "card"):
            yield "card", *m.span()
    for p in (SA_MOBILE, SA_LAND, ODD_MOBILE):
        yield from (("phone", *_with_extension(t, m)) for m in p.finditer(t))
    for m in SA_ID.finditer(t):
        near = _nearest_word(t, *m.span())
        if near == "id" or (luhn(_digits(m.group())) and near != "order"):
            yield "national_id", *m.span()
    yield from (("national_id", *m.span(1)) for p in (PASSPORT, SOCIAL) for m in p.finditer(t))
    for m in WORLD_PHONE.finditer(t):
        if 8 <= len(_digits(m.group())) <= 15 and not TOLL_FREE.match(m.group()):
            yield "phone", *_with_extension(t, m)
    for p in (US_PHONE, LOCAL_PHONE):
        for m in p.finditer(t):
            if 9 <= len(_digits(m.group())) <= 11 and not TOLL_FREE.match(_digits(m.group())) and _nearest_word(t, *m.span()) != "order":
                yield "phone", *_with_extension(t, m)
    for m in SOME_NUMBER.finditer(t):
        if re.fullmatch(r"\d{4}-\d\d?-\d\d?|\d\d?-\d\d?-\d{4}", m.group()):
            continue
        near = _nearest_word(t, *m.span())
        if near == "id" or (near == "phone" and not re.match(r"9200|800", _digits(m.group()))):
            yield "national_id" if near == "id" else "phone", *m.span()
    yield from (("phone", *m.span()) for m in IN_WORDS.finditer(t))
    for m in USER.finditer(t):
        name = m.group("name").rstrip(".")
        if re.search(r"[\d._]", name) and name.lower() not in NOBODY and not re.search(r"(?i)^(?:id|name|test|admin|root|user|guest|example|service|app|db|the)[._\d]*$|_(?:id|name|agent|input|data|list|type)s?$|^user[._]|\.(?:py|js|com|json|name|id|email)$", name):
            yield "username", m.start("name"), m.start("name") + len(name)
    yield from (("username", *m.span(1)) for m in HOME.finditer(t) if m.group(1).lower() not in NOBODY)


# --- Computers and accounts -----------------------------------------------------------------------------------------------
IPV4 = re.compile(r"(?<![\w.+-])(?:\d{1,3}[.٫]){3}\d{1,3}(?![\w-]|[.٫]\d)")
IPV6 = re.compile(r"(?<![\w:.])(?:[0-9A-Fa-f]{1,4}:|::)(?:[0-9A-Fa-f]{0,4}:){1,6}[0-9A-Fa-f]{0,4}(?![\w:])")
MAC = re.compile(r"(?<![\w:-])[0-9A-Fa-f]{2}(?:([:-])[0-9A-Fa-f]{2})(?:\1[0-9A-Fa-f]{2}){4}(?![\w:-])")
PUBLIC_IP = frozenset("8.8.8.8 8.8.4.4 1.1.1.1 1.0.0.1 9.9.9.9 149.112.112.112 208.67.222.222 208.67.220.220 94.140.14.14 94.140.15.15 76.76.2.0 1.2.3.4".split())
IP_WORD = re.compile(r"(?i)\bips?\b|\bipv4|address|\b(?:server|host|ping|ssh|rdp|router|gateway|dns|proxy|vpn|subnet|firewall|network|client|from|connect\w*|inet|port|printer|camera|nas)\b|[اآ]ي ?بي|عنوان|سيرفر|خادم|راوتر|شبك[ةه]|طابع[ةه]|كاميرا")
VERSION_WORD = re.compile(r"(?i)(?:\bv|\bver(?:sion)?|\bbuild|\brelease|\bfirmware|\bdriver|\bupdate[ds]?(?: to)?|\bupgrade[ds]?(?: to)?|\bsection|\bclause|\bchapter|\barticle|[اإ]صدار[ء-ي]*|نسخ[ةه]|تحديث|بند|البند|ماد[ةه]|الماد[ةه]|فقر[ةه])[\s.:#=\"'(]{0,3}$")
INSIDE = r"(?:local|lan|internal|corp|intranet|intra|localdomain|private|ad|domain|home\.arpa)"
_HOST = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,40}[A-Za-z0-9])?"
HOSTS = [
    re.compile(rf"(?<![\w.@/-])(?:{_HOST}\.){{1,4}}{INSIDE}(?![\w-]|\.\w)|(?<=[@/])(?:{_HOST}\.){{1,4}}{INSIDE}(?![\w-]|\.\w)"),
    re.compile(r"(?<![\w.-])(?:DESKTOP|LAPTOP|WIN|PC|MSI|desktop|laptop)-(?=[A-Za-z0-9-]*\d)[A-Za-z0-9-]{4,15}(?![\w-])"),  # the names Windows gives
    re.compile(r"(?<![\w.-])(?:LT|LAP|WS|NB|DT|MAC|MBP|PC|WKS|TAB|SRV)-(?:[A-Z]{2,8}-)?[A-Z]{0,4}\d{2,6}(?![\w-])"),
    re.compile(r"(?i)(?<![\w.-])(?:[a-z0-9]+[-_]){1,3}(?:pc|laptop|desktop|notebook|workstation|macbook(?:[-_](?:pro|air))?|mbp|imac|thinkpad|surface|iphone|ipad|phone|server|nas|printer)(?:[-_]?\d{1,3})?(?![\w-])"),
    re.compile(r"(?i)(?<![\w.-])(?=[a-z0-9-]*\d)(?=[a-z0-9-]*(?:srv|svr|server|db|sql|dc|file|fs|nas|web|app|mail|vpn|prod|stg|staging|backup|bkp|print|prn|fw|sw|rtr|router|node|worker|cache|redis|proxy|gw|erp|crm|hq|esx|vm|k8s|jenkins|gitlab)\d{0,3}(?:-|(?![a-z0-9])))[a-z]{2,12}\d{0,3}(?:-[a-z0-9]{1,12}){1,4}(?![\w-]|\.\w)"),
    re.compile(r"(?<![\w\\\[-])\\\\(?!x[0-9A-Fa-f]{2})(?P<name>[A-Za-z0-9][\w.-]{2,40})(?=\\[\w$])"),  # \\server\share
    re.compile(r"(?m)^(?:[A-Z][a-z]{2} [ \d]\d \d\d:\d\d:\d\d|\d{4}-\d\d-\d\dT[\d:.+Z-]+) (?P<name>[\w.-]{2,40})(?= [\w./-]+(?:\[\d+\])?:)"),  # a system log
    re.compile(r"(?<![\w.])[A-Za-z][\w.-]{1,30}@(?P<name>[A-Za-z][\w-]{2,40})(?=:[~/]|[\s\]:'\"]|$)"),  # user@machine:~$
    re.compile(r"(?i)\b[a-z][a-z0-9+]{2,15}://[^\s/@]{1,120}@(?P<name>[a-z][\w.-]{2,60})(?=[:/?\s\"']|$)"),  # the machine in a database address
    re.compile(r"(?i)(?<![a-z])(?:host ?name|(?:computer|machine|device|server|pc|laptop|node|workstation|printer)[ _-]?name|db[_-]?host|host|server|data source)[\"']?\s{0,2}(?:[=:]|\bis\b(?= [\"']?[\w.]*[\d-]))\s{0,2}[\"']?(?P<name>[a-z][\w.-]{2,60})"),
    re.compile(r"(?i)\b(?:computer|machine|server|laptop|workstation|node|host|printer|pc|ssh|ping|rdp|remote into|connect(?:ed)? to|log(?:ged)? (?:in ?)?(?:on ?)?to)(?: (?:is|named|called|name|to|into|the|server|host|machine|vm)){0,4} [\"'`]?(?P<name>(?=[\w.-]*[\d-])(?=[\w.-]*[a-z])[a-z][\w-]{3,40}(?:\.[\w-]+)*)"),
    re.compile(r"(?i)(?:(?:ال)?(?:جهاز|كمبيوتر|سيرفر|خادم|لابتوب|طابع[ةه]|حاسب|راوتر|هوست|شبك[ةه])(?:ي|ه|ها|ك|نا)?)(?: (?:ال)?[ء-ي]+){0,2}[ :=\"'(«“]{1,3}(?P<name>(?=[\w.-]*[\d-])[a-z][a-z0-9_-]{3,40}(?:\.[a-z0-9-]+)*)"),
    re.compile(r"(?P<name>\b(?:[A-Z][a-z]+(?:['’]s)|[A-Z][a-z]+s) (?:iPhone|iPad|MacBook(?: (?:Pro|Air))?|iMac|Galaxy|Laptop|PC)\b)(?= ?(?:[)\"'”,.:;]|$|\n))"),
]
NOT_HOST = re.compile(
    r"(?i)^(?:localhost|example|test|your|my|the|none|null|true|false|default|x{3,}|.*-v\d+$|web-app.*|sql-(?:19|20)\d\d$|.*(?:example|placeholder|changeme).*|(?:iphone|galaxy|ipad|pixel|redmi|macbook|thinkpad|surface|windows|ubuntu|debian|python|node|gpt|usb|wi-?fi|e-mail|covid|sha|utf|iso|rfc|cve)[-_ ]?.*"
    r"|(?:re|pre|co|non|multi|single|self|client|cross|read|open|long|full|end|end-to-end|third|two|one|peer|high|low|real|on|off|up|built|well|in)-.*|(?:gaming|work|new|old|hp|dell|lenovo|asus|acer|apple|samsung|canon|epson|smart|home|mobile|cell|windows|office|desk|the|web|app|file|mail|print|game|dedicated|cloud|virtual|proxy|database|db|sql)[-_](?:pc|laptop|desktop|phone|server|printer|notebook|workstation|nas)s?"
    r"|(?:[\w-]+\.)+(?:com|org|net|io|dev|app|ai|sa|gov|edu|py|js|ts|json|ya?ml|txt|log|conf|cfg|ini|sh|exe|zip|md|html?|css|php|csv|pdf|docx?|xlsx?)|[\w-]*\d{4}-\d\d(?:-\d\d)?|(?:order|invoice|inv|ticket|ref|case|req|po|so|issue|bug|jira|room|flight|part|model)[-_].*)$"
)
HANDLE = re.compile(r"(?<![\w@/.`-])@(?P<name>[A-Za-z_][\w.]{2,29})(?![\w@/(-])")
HANDLE_WORD = re.compile(r"(?i)twitter|insta|snap|tiktok|telegram|\bx\b|threads|github|discord|linkedin|handle|follow|\bdm\b|\bmy account|tagged|mention|تويتر|سناب|[اإ]?نستا?[قغج]?رام|انستا|تيك ?توك|تلي?[جغق]رام|حساب|تابع|يوزر|منشن")
SOCIAL_NAME = re.compile(r"(?i)(?:\b(?:twitter|instagram|insta|ig|snap(?:chat)?|tiktok|telegram|discord|github|gitlab|steam|psn|handle|nickname|gamertag)(?: (?:account|handle|user|name|id|username))?|(?:ال)?(?:سناب(?:ي|ه|ها|ك)?(?: ?شات)?|تويتر|[اإ]?نستا?[قغج]رام|انستا|تيك ?توك|تلي?[جغق]رام|حسابي|حسابه|حسابها))(?:\s?(?:is|:|=|هو)\s?@?|\s@?(?=[\w.-]*[\d_.]\w))(?P<name>[A-Za-z_][\w.-]{2,29})(?![\w@/])")
LOGIN = re.compile(  # user=..., "logged in as ...", CORP\\name, ssh name@...
    r"(?i)(?:\b(?:user(?:name)?|login|uid|account|owner|(?:DB|PG|SMTP|MYSQL|FTP|SSH)_?USER(?:NAME)?)[\"']?\s?[=:]\s?[\"']?|\b(?:log(?:ged|s|ging)? ?in|sign(?:ed|s|ing)? ?in|login|authenticated) as (?:user )?[\"'`]?|\b(?:password|publickey|session opened|session closed|failed|login|authentication) for (?:invalid )?(?:user )?[\"']?"
    r"|(?:ال)?يوزر(?: ?نيم)?(?:ي|ه|ها|ك)?\s?(?:هو|:|=)?\s?|(?:اسم )?(?:ال)?مستخدم(?: هو)?\s?[:=]?\s?|\b(?:last login|created|changed|modified|opened|submitted|closed|locked) by (?=\w*[\d_.]\w))(?P<name>[A-Za-z][A-Za-z0-9._-]{2,29})(?![\w@(/=]|\.\w)"
)
DOMAIN_USER = re.compile(r"(?<![\w\\:/.])[A-Z][A-Z0-9-]{1,14}\\(?P<name>[A-Za-z][\w.-]{2,30})(?![\w\\])")
AT_MACHINE = re.compile(r"(?i)(?:\b(?:ssh|scp|sftp|rsync|mosh)\b[^\n@]{0,40}[\s'\"]|^|[\[\s])(?P<name>[a-z][\w.-]{1,30})@(?=(?:\d{1,3}\.){3}\d|[A-Za-z][\w-]{2,40}(?::[~/]|[\s\]:'\"]|$))", re.M)
URL_USER = re.compile(r"(?i)\b[a-z][a-z0-9+]{2,15}://(?P<name>[a-z][\w.-]{2,30})(?=:[^\s@/]{1,100}@|@)")
ACCOUNT = re.compile(r"(?<![\w.@/\\$-])[a-z]{1,12}(?:[._][a-z]{3,14}|_?\d{2,4}|[._][a-z]{3,14}_?\d{1,4})(?![\w@(/=\[]|[.-]\w)")
WITH_PASS = re.compile(r"(?i)\b(?:user(?:name)?|login)(?: is|:| =)\s?(?P<name>[a-z][\w.-]{2,29})(?=[ ,;]{1,3}(?:and |with )?(?:the |my )?(?:pass|pw|pin))")
NOT_USER = re.compile(
    r"(?i)^(?:id|name|username|user|users|test|admin|administrator|root|guest|example|service|system|app|db|the|this|new|old|and|not|for|with|from|null|none|true|false|string|str|int|varchar|text|required|optional|your.*|my.*|anonymous|nobody|postgres|mysql|redis|nginx|www-data|ubuntu|debian|centos|"
    r"ec2-user|git|default|public|sa|dbo|owner|member|manager|support|info|sales|usual|normal|expected|soon|below|above|here|there|invalid|unknown|page|form|screen|button|failed|error|success|password|email|phone|https?|localhost|a|an|it|is|was|now|again|today|media|import|property|override|app|staticmethod|classmethod|dataclass|param|return|returns|everyone|here|channel|all)$|_(?:id|name|agent|input|data|list|type)s?$|^user[._]|\.(?:py|js|com|json|name|id|email)$"
)


def _machines(t: str) -> Iterator[tuple[str, int, int]]:
    for m in URL_USER.finditer(t):
        if not NOT_USER.match(m.group("name")):
            yield "username", *m.span("name")
    for m in IPV4.finditer(t):
        plain = m.group().replace("٫", ".")
        parts = [int(x) for x in plain.split(".")]
        if max(parts) > 255 or plain in PUBLIC_IP or parts[0] in (0, 127) or parts[0] >= 224 or any(len(x) > 1 and x[0] == "0" for x in plain.split(".")):
            continue
        if VERSION_WORD.search(t, max(0, m.start() - 24), m.start()):
            continue
        home = parts[0] == 10 or parts[:2] in ([192, 168], [169, 254]) or (parts[0] == 172 and 16 <= parts[1] < 32) or (parts[0] == 100 and 64 <= parts[1] < 128)
        cued = IP_WORD.search(t, max(0, m.start() - 60), m.start()) or t[m.end() : m.end() + 1] in (":", "/")
        if home or parts[0] > 20 or cued:
            yield "ip", *m.span()
    for m in IPV6.finditer(t):
        v = m.group().rstrip(":") if not m.group().endswith("::") else m.group()
        try:
            address = ipaddress.IPv6Address(v)
        except ValueError:
            continue
        if not (address.is_loopback or address.is_unspecified) and re.search(r"\d", v) and (v.count(":") > 2 or re.match(r"(?i)(?:fe80|f[cd]\w\w|2\w{3})::\w", v)) and not v.lower().startswith(("2001:4860:4860", "2606:4700:4700")):
            yield "ip", m.start(), m.start() + len(v)
    yield from (("ip", *m.span()) for m in MAC.finditer(t) if len(set(re.sub(r"\W", "", m.group().lower()))) > 1)
    for p in HOSTS:
        for m in p.finditer(t):
            a, b = m.span("name") if "name" in p.groupindex else m.span()
            while b > a and t[b - 1] in ".-_":
                b -= 1
            if not NOT_HOST.match(t[a:b]):
                yield "host", a, b
    known = lexicon()
    for m in ACCOUNT.finditer(t):  # "it.hamad", "salem_91"
        for part in re.split(r"[._]", re.sub(r"\d+$", "", m.group())):
            hit = known.get(part.lower()) if len(part) > 3 and part.lower() not in LOWER_WORDS else None
            if hit and not hit.everyday and (hit.group != "western-family" or "." in m.group()) and not NOT_USER.match(m.group()):
                yield "username", *m.span()
                break
    for m in WITH_PASS.finditer(t):
        if not NOT_USER.match(m.group("name")):
            yield "username", *m.span("name")
    for p in (DOMAIN_USER, AT_MACHINE, LOGIN, SOCIAL_NAME, HANDLE):
        for m in p.finditer(t):
            name = m.group("name").rstrip("._-")
            if NOT_USER.match(name) or NOT_HOST.match(name):
                continue
            if p is HANDLE:
                line = t[t.rfind("\n", 0, m.start()) + 1 : m.start()]
                if not re.search(r"[\d_.]", name) and not HANDLE_WORD.search(line[-60:]) or not line.strip() and re.match(r"[(\s]*\n\s*(?:def|class|function|public|private|async|export|const|@)", t[m.end() :]):
                    continue
            if p is LOGIN and not re.search(r"[\d._=:]", name + t[m.start() : m.start("name")]) and not re.search(r"(?i) as |for |مستخدم|يوزر", t[m.start() : m.start("name")]):
                continue
            if p is SOCIAL_NAME and re.match(r"(?i)git|steam|discord|حساب", m.group()) and not re.search(r"[\d_.@]", t[m.start() : m.end()]):
                continue  # "GitHub: issues, pull requests"
            yield "username", m.start("name"), m.start("name") + len(name)


# --- Birth dates and number plates ------------------------------------------------------------------------------------------
_MONTH = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"
    r"|يناير|فبراير|مارس|[أاإ]بريل|مايو|يوني[وه]|يولي[وه]|[أا]غسطس|سبتمبر|[أا]كتوبر|نوفمبر|ديسمبر|جانفي|فيفري|[أا]فريل|ماي|جوان|جويلي[ةه]|[أا]وت"
    r"|كانون (?:ال)?(?:[أا]ول|ثاني)|شباط|[آا]ذار|نيسان|[أا]يار|حزيران|تموز|[آا]ب|[أا]يلول|تشرين (?:ال)?(?:[أا]ول|ثاني)"
    r"|محرم|صفر|ربيع (?:ال)?(?:[أا]ول|ثاني|[آا]خر)|جماد[ىي] (?:ال)?(?:[أا]ول[ىي]?|ثاني[ةه]?|[آا]خر[ةه]?)|رجب|شعبان|رمضان|شوال|ذ[وي] (?:ال)?(?:قعد[ةه]|حج[ةه]))\.?"
)
_YEAR = r"(?:(?:19|20)\d\d|1[34]\d\d)"
_ERA = r"(?: ?(?:هـ|ه|م|AH|CE)(?![ء-يA-Za-z]))?"
_DAY_AR = (
    r"(?:ال)?(?:[أا]ول|ثاني|ثالث|رابع|خامس|سادس|سابع|ثامن|تاسع|عاشر|حادي)(?: ?عشر| و?ال?(?:عشرين|ثلاثين))?(?: من)?(?: شهر)?"
)
_DAY_EN = r"(?:the )?(?:twenty[- ]|thirty[- ])?(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|thirteenth|fourteenth|fifteenth|sixteenth|seventeenth|eighteenth|nineteenth|twentieth|thirtieth)(?: of)?"
FULL_DATE = rf"(?:(?:{_DAY_AR}|{_DAY_EN}) {_MONTH},? (?:عام |سن[ةه] )?{_YEAR}|\d{{4}} ?[/.-] ?\d{{1,2}} ?[/.-] ?\d{{1,2}}(?!\d)|\d{{1,4}} ?[/.-] ?\d{{1,2}} ?[/.-] ?\d{{2,4}}|(?:the )?\d{{1,2}}(?:st|nd|rd|th)?[ -](?:of |من |شهر )*{_MONTH}(?:,? (?:عام |سن[ةه] )?['’]?|-)\d{{2,4}}|{_MONTH} \d{{1,2}}(?:st|nd|rd|th)?,? {_YEAR}){_ERA}"
SHORT_DATE = rf"(?:{_MONTH},? {_YEAR}|(?:the )?\d{{1,2}}(?:st|nd|rd|th)?[ -](?:of )?{_MONTH}(?![ء-يa-z])|{_MONTH} \d{{1,2}}(?:st|nd|rd|th)?(?!\d)|\d{{1,2}}[/-]\d{{1,2}}(?![\d/-]))"
BIRTH = re.compile(
    r"(?i)(?:\bd\.? ?o\.? ?b\b\.?|\bborn\b|\bbirth[ _-]?(?:date|day)?\b|\bb-?day\b|(?:ال|وال|و|ب)?ميلاد(?:ي|ك|ه|ها)?(?![ء-ي])|(?:ال|وال|و|من )?مواليد|مولود[ةه]?|[اإ]?نولدت?(?![ء-ي])|(?:ال)?ولاد(?:ت[يهك]ا?|[ةه])(?![ء-ي])|(?<![ء-ي])ولدت?(?= (?:في|يوم|عام|سن[ةه]|بتاريخ|\d))|(?<![ء-ي])ولد(?:ت)? (?:ابن|بنت|ولد|طفل|حفيد)[ء-ي]{0,3}(?= (?:في|يوم|عام|سن[ةه]|بتاريخ|\d)))"
)
AFTER_BIRTH = re.compile(rf"(?i)(?P<gap>[^\n.!?؟]{{0,34}}?)(?<!\d)(?:(?P<full>{FULL_DATE})|(?P<short>{SHORT_DATE}))(?!\d)")
BIRTH_YEAR = re.compile(rf"(?i)[\s:=\"']{{0,4}}(?:(?:in|عام|سن[ةه]|في|من|هو|is)\s+){{0,2}}({_YEAR}{_ERA})(?![\d/.-]*\d)")
BEFORE_BIRTH = re.compile(rf"(?i)(?<!\d)({FULL_DATE})\s?\(?(?:d\.?o\.?b|birth)")

_L = r"[أاإآبحدرسصطعقكلمنهوىي]"
AR_PLATE = re.compile(rf"(?<![ء-ي\d/.:-])(?:{_L}[ -]{{1,2}}{_L}[ -]{{1,2}}{_L}[ -]{{0,3}}\d{{1,4}}|\d{{1,4}}[ -]{{1,3}}{_L}[ -]{{1,2}}{_L}[ -]{{1,2}}{_L}(?![ -]{{1,2}}(?:{_L}(?![ء-ي])|\d)))(?![ء-ي\w]|[.:/]\d)")
_PLATE = r"(?:\d{2} [A-Z]{1,3} \d{2,4}|[A-Z]{2}\d{2}[ -]?[A-Z]{3}|[A-Z]{1,3}[ -]?\d{1,3}[ -][A-Z]{1,3}|[A-Z](?: ?[A-Z]){0,3}[ -]?\d{2,5}|\d{1,5}[ -]?[A-Z](?: ?[A-Z]){1,3}|\d{1,3}[ -]?[A-Z]{1,3}[ -]?\d{2,4})(?![\w])"
PLATE_WORD = re.compile(rf"(?i:\bplates?\b(?: (?:no\.?|number|is))*|\b(?:registration|reg\.?)(?: (?:no\.?|number|is|plate))+|\bnumber ?plate|لوح[ةه]|لوحت[هيك]?ا?)[^\n\d]{{0,22}}?(?<![\w])(?P<plate>{_PLATE}|{_L}{{3}} ?\d{{1,4}}(?!\w)|\d{{1,4}} ?{_L}{{3}}(?![ء-ي]))")
CAR = re.compile(r"(?i:\b(?:car|vehicle|truck|van|taxi|suv|pickup|motorbike)\b|سيار[ةهت]|مركب[ةهت]|وانيت|شاحن[ةه]|باص|موتر|دباب)[^\n\d]{0,14}?(?<![\w])(?!BMW|GMC|KIA|RAM|SUV|MG )(?P<plate>[A-Z]{3}[ -]?\d{4}|\d{4}[ -][A-Z]{3}|[A-Z]{2}\d{2}[ -]?[A-Z]{3})(?![\w])")


# One of these on the same line turns a plate-shaped word into a plate, however far apart they are.
CAR_NEAR = re.compile(
    r"(?i)\b(?:car|vehicle|plates?|registration|reg|parking|parked|permit|van|truck|taxi|suv|pickup|motorbike|toyota|camry|corolla|hyundai|elantra|accent|sonata|kia|honda|accord|civic|nissan|patrol|sunny|ford"
    r"|taurus|lexus|mazda|chevrolet|tahoe|gmc|yukon|jeep|bmw|mercedes|audi|tesla|hilux|land ?cruiser)\b"
    r"|لوح[ةهت]|سيار|مركب[ةهت]|موقف|مواقف|موتر|وانيت|شاحن[ةه]|تاكسي|تويوتا|كامري|كورولا|هايلكس|هيونداي|[إا]لنترا|سوناتا|[أا]كسنت|كيا|هوندا|[أا]كورد|نيسان|باترول|فورد|تورس|لكزس|مازدا|شفروليه|تاهو|جمس|يوكن|جيب|مرسيدس"
)
_A = "[ء-ي]"
GULF_PLATE = re.compile(r"(?i)(?:\bplates?\b|لوح[ةهت](?! (?:ال)?(?:[إا]علان|مفاتيح|تحكم)))[^\n\d]{0,20}(?<!\d)(?P<plate>(?:[A-Z]{3}-)?\d{1,2} ?[/-] ?\d{3,6})(?![\d/-])")
PLATE_SHAPE = re.compile(
    r"(?<![\w./#-])(?:[A-Z]{3}[ -][A-Z][ -]\d{3,5}|\d [A-Z]{3} \d{3}|[A-Z]{3} \d{3,4} [A-Z]{3}|[A-Z]{3}[ -]?\d{3,4}|\d{3,4}[ -]?[A-Z]{3}|[A-Z]{2}\d{2}[ -]?[A-Z]{3}|[A-Z]{1,3}[ -]\d{1,4}[ -][A-Z]{1,3}|\d{1,3}[ -][A-Z]{1,3}[ -]\d{2,4}|[A-Z]{1,2}-[A-Z]{1,2} ?\d{1,4}"
    r"|[A-Z](?:[ -][A-Z]){1,2}[ -]\d{1,4}|\d{1,4}(?:[ -][A-Z]){2,3})(?![\w/#-]|\.\d)"
    rf"|(?<![ء-ي\d/.:-])(?:(?!و ){_A}(?:[ ./|-]{{1,3}}{_A}){{1,2}}[ ./|-]{{1,3}}\d{{1,4}}|\d{{1,4}}[ ./|-]{{1,3}}{_A}(?:[ ./|-]{{1,3}}{_A}){{1,2}})(?![ء-ي\w]|[.:/]\d)"
)
NOT_PLATE = re.compile(
    r"^(?:X+|A ?B ?C)[ -]?\d+$|^[A-Z]+[ -]?(?:0+|1234?)$|^(?:0+|1234?)[ -]?[A-Z]+$|^\D+0{3,}$|\b(?:SAR|USD|KWD|AED|EUR|GBP|EGP|QAR|OMR|BHD|JOD|INR|PKR|PHP|SR|KD|BMW|GMC|KIA|AMG|GL[ABCES]|CL[AKS]|SUV|RAM|GTI|GTR|RAV|CRV|ISO|RPM|KM|KMH|MPH|HP|CC|GPS|VAT|TAX|PDF|INV|REF|ORD|PO|NO|ATM|CVT|ABS|LED|VIN|AM|PM|SV|EK|XY|QR"
    r"|FROM|THE|AND|FOR|TO|OF|MAX|MIN|EST|JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\b"
)
OTHER_THING = re.compile(r"(?i)(?:flight|order|invoice|ref(?:erence)?|booking|ticket|course|model|part|error|room|gate|رحل[ةه]|طلب|فاتور[ةه]|حجز|موديل|مقرر|تذكر[ةه])[ \w:#.ء-ي]{0,9}$")


def _births(t: str) -> Iterator[tuple[int, int]]:
    for m in BIRTH.finditer(t):
        year = BIRTH_YEAR.match(t, m.end())
        date = AFTER_BIRTH.match(t, m.end())
        if date:
            yield date.span("full" if date.group("full") else "short")
        elif year:
            yield year.span(1)
    yield from (m.span(1) for m in BEFORE_BIRTH.finditer(t))


def _plates(t: str) -> Iterator[tuple[int, int]]:
    found = [m.span() for m in AR_PLATE.finditer(t)]
    for p in (PLATE_WORD, CAR, GULF_PLATE):
        found += [m.span("plate") for m in p.finditer(t) if not re.fullmatch(r"X+[ -]?[0X]+", m.group("plate"))]
    for m in PLATE_SHAPE.finditer(t):
        a, b = max(t.rfind("\n", 0, m.start()) + 1, m.start() - 90), min(t.find("\n", m.end()) % (len(t) + 1), m.end() + 50)
        if (CAR_NEAR.search(t, a, m.start()) or CAR_NEAR.search(t, m.end(), b)) and not NOT_PLATE.search(m.group()) and not OTHER_THING.search(t, a, m.start()):
            found.append(m.span())
    end = start = -1
    for a, b in sorted(found):  # two rules may each see a part of the same plate
        if a >= end:
            if end > 0:
                yield start, end
            start = a
        end = max(end, b)
    if end > 0:
        yield start, end


# --- Places -------------------------------------------------------------------------------------------------------------
_AR = r"[ء-ي]+"
_HONOR = r"(?:الملك|الملكة|الأمير|الامير|الأميرة|الإمام|الامام|الشيخ|أبو|ابو|أبي|ابي|عبد|بن|ابن|أم|ام|بني|وادي|جبل|عين|بئر|دار|باب|ذات|خالد|عمر|عثمان|علي|طارق|سعد|زيد|صلاح)"
_STREET_NAME = rf"(?:رقم )?(?:\d+|(?!ال)[ء-ي]+ ال(?!يوم(?![ء-ي])|[آا]ن(?![ء-ي])|لي(?![ء-ي])|ذي|تي(?![ء-ي])|قريب|مزدحم|رئيسي)[ء-ي]+|(?:{_HONOR} )+{_AR} ال(?:[ء-ي]+[يةه]|صديق|خطاب|عاص|وليد)(?![ء-ي])|ال[ء-ي]+ ال[ء-ي]+(?= ?\d)|(?:{_HONOR} )*{_AR}(?: بن {_AR}(?: {_AR})?| العام(?![ء-ي]))?)"
NOT_ROAD = r"(?!(?:بديل|[آا]خر|مختصر|مسدود|مغلق|سريع|سالك|قصير|جديد|فرعي|رئيسي|مزدحم|زراعي|ترابي|[إا]لى|من|في|على|عن|هو|هي|ما|لا|كان|لم|[إا]سقاط)(?![ء-ي])|الع?ودة|العودة|البحث|الخط[أا]|البريد|التطبيق|الموقع|البنك|المطار|السفر|واحد|طويل|ال?عام)"
NUM = r"(?:رقم ?)?(?:\d+[A-Za-zأ-ي]?|[A-Z]-?\d{0,4})(?![\w])"
_NTH = r"(?:ال)?(?:[أا]رضي|[أا]ول[ىي]?|ثاني[ةه]?|ثالث[ةه]?|رابع[ةه]?|خامس[ةه]?|سادس[ةه]?|سابع[ةه]?|ثامن[ةه]?|تاسع[ةه]?|عاشر[ةه]?|[أا]خير)"
_BIG_CITY = r"(?:ال)?(?:رياض|دمام|خبر|منور[ةه]|قاهر[ةه]|كويت|دوح[ةه]|طائف|جد[ةه]|مك[ةه]|[أا]بها|تبوك|دبي|عمان|بيروت|بغداد|[اإ]سكندري[ةه])"
STRONG_AR = [
    re.compile(rf"(?<![ء-ي])(?:[وف]?[بل]?)(حي (?=ال|\d|الأ|[أ-ي]+(?: ال|[،,])){_AR}(?: (?:الشرقي|الغربي|الشمالي|الجنوبي)[ةه]?)?)"),
    re.compile(rf"(?<![ء-ي])[وف]?[بل]?((?:ال)?(?:شقة|شقه|فيلا|فلة|عمارة|عماره|منزل رقم|بيت رقم|مبنى|وحدة رقم|بلوك|بناية|برج(?= {NUM})) {NUM})"),
    re.compile(rf"(?<![ء-ي])[وف]?[بل]?((?:ال)?حي {_NTH}(?![ء-ي]))"),
    re.compile(r"(?<![ء-ي])[وف]?[بل]?((?:(?:ال)?(?:مجمع|كمباوند|كومباوند|[إا]سكان|قري[ةه]) (?:ال)?[ء-ي]+ (?:ال)?سكني[ةه]?)|(?:كمباوند|كومباوند) [ء-ي]+)"),
    re.compile(r"(?:العنوان الوطني|عنواني الوطني|عنوان وطني)[ :]{1,3}(\d{4}،? (?:[ء-ي]+ ){0,4}[ء-ي]+)"),
    re.compile(r"(?<![ء-ي])[وف]?((?:ص ?\. ?ب\.?|صندوق (?:ال)?بريد|(?:ال)?رمز (?:ال)?بريدي)(?: هو| رقم)?[ :]{0,3}\d{3,6})"),
]
STREET_AR = re.compile(rf"(?<![ء-ي])[وف]?[بل]?((?:شارع|طريق|ممر) {NOT_ROAD}{_STREET_NAME})")
DISTRICT = (
    "(?:الملقا|النرجس|الياسمين|الصحافة|الصحافه|العقيق|حطين|القيروان|العارض|الربيع|الندى|الغدير|النفل|الواحة|الازدهار|التعاون|المصيف|المروج|الورود|السليمانية|العليا|الملز|البطحاء|السويدي|الشفا|العزيزية|الدار البيضاء|النسيم|الروضة|الروضه|القدس|المونسية"
    "|قرطبة|غرناطة|اشبيلية|إشبيلية|الحمراء|الخليج|النظيم|الرمال|لبن|ظهرة لبن|طويق|عرقة|نمار|بدر|المعذر|المربع|الشميسي|الفيصلية|الصفا|المروة|السلامة|الشاطئ|النعيم|النهضة|الرحاب|البوادي|الفيحاء|الأندلس|الاندلس|الخالدية|البساتين|المحمدية|أبحر الشمالية|أبحر"
    "|الشرفية|بني مالك|النزهة|الريان|الشوقية|العوالي|الزاهر|الرصيفة|الششة|النوارية|الجامعيين|الشعلة|الفرسان|العنود|الراكة|الراكه|العقربية|الثقبة|الحزام الذهبي|الدانة|التحلية|الكورنيش|الضباب|الموظفين)(?![ء-ي])"
)
WEAK_AR = re.compile(
    rf"(?<![ء-ي])[وف]?[بل]?({DISTRICT}(?= ?[،,-]? ?(?:مقابل|خلف|ورا|جنب|بجوار|بجانب|قرب|قريب|شارع|طريق|عمار[ةه]|فيلا|شق[ةه]|مبنى|بيت|رقم \d|مخرج|\d))|مخرج \d{{1,2}}(?!\d))|(?<![ء-ي])[وف]?[بل]?((?:(?:ال)?دور|(?:ال)?طابق|مكتب|غرفة|غرفه|برج|مجمع|كامب|قطعة|قطعه|وحدة|مدخل|منزل|بيت|رقم|خلف|بجوار|مقابل|قرب|مستودع|محل|معرض|ورش[ةه]|استراح[ةه]|شالي[ةه]|مزرع[ةه]|صالة|جاد[ةه]|حارة|زقاق|سكة) (?:{NUM}|{_NTH}(?![ء-ي]))"
    rf"|(?:ال)?رقم (?:ال)?(?:[إا]ضافي|فرعي|موحد للمبنى)[ :]{{0,2}}\d{{4}}(?!\d)|(?:ال)?(?:مبنى|بوابة|بلوك|برج|مدخل|عمار[ةه]) [أ-يA-Z](?![\w])|(?:عمارة|عماره|برج|مجمع|مبنى|سكن|ميدان|حارة|زقاق|درب) ال[ء-ي]+(?: ال(?:سكني|تجاري|طبي)[ةه]?)?"
    rf"|(?:(?:المدين[ةه]|المنطق[ةه]) )?(?:ال)?صناعي[ةه](?= ?[،,])|(?:(?:المدين[ةه]|المنطق[ةه]) )?(?:ال)?صناعي[ةه] (?:{_NTH}|ال?جديد[ةه]|ال?قديم[ةه])(?![ء-ي])|مدين[ةه] (?!{_BIG_CITY})[ء-ي]+|(?:ال)?رمز(?: (?:ال)?بريدي)?[ :]{{1,2}}\d{{5}}(?!\d)"
    r"|(?<=في )ال[ء-ي]+(?= (?:قطع[ةه]|بلوك) \d)"
    r"|(?:وراء?|خلف|جنب|بجانب|بجوار|جوار|قدام|[أا]مام|مقابل|قرب|قريب من) (?:ال)?(?:مسجد|جامع|مدرس[ةه]|محط[ةه]|بقال[ةه]|صيدلي[ةه]|مستشفى|سوق|مطعم|دوار|[إا]شار[ةه]|بنك|مول|حديق[ةه]|محل|مجمع)(?: (?!في |و|على )[ء-ي]{3,})?"
    rf"|(?:{_NTH}|[آا]خر) (?:بيت|شارع|عمار[ةه]|فيلا|لف[ةه]|دوار|باب)(?: على (?:ال)?(?:يمين|يسار|شمال)[كه]?)?)"
)
_CAP = r"(?:[A-Z][\w'.-]{0,40}|\d{1,3}(?:st|nd|rd|th))"
_KIND = r"(?:Street|St\.?|Road|Rd\.?|Avenue|Ave\.?|Lane|Ln\.?|Drive|Dr\.?(?= ?,)|Boulevard|Blvd\.?|Court|Ct\.?|Way|Close|Place|Square|Terrace|Crescent|Highway|Hwy|Gardens|Grove|Row|Mews|Walk|Heights|Gate|View|Hill|Quay|Rise|Parade|Circle|Loop|Alley)"
# Words that show a sentence, not a street: "2 people on the road".
_PLAIN = r"(?:the|an?|of|on|in|at|to|and|or|for|from|with|by|is|are|was|people|cars?|way|lanes?|min(?:ute)?s?|hours?|km|miles?|metres?|meters?|days?|weeks?|months?|years?|times?|accidents?|blocks?|along|off|across|down|up|per|this|that|my|your|our|his|her)"
_STATES = "A[KLRZ]|C[AOT]|D[CE]|FL|GA|HI|I[ADLN]|K[SY]|LA|M[ADEINOST]|N[CDEHJMVY]|O[HKR]|PA|RI|S[CD]|T[NX]|UT|V[AT]|W[AIVY]"
STRONG_EN = [
    re.compile(r"\b\d{1,4}[A-Za-z]? (?:The )?[A-Z][a-z]{2,10}(?:way|side|gate|croft|bourne|wharf|mead)\b"),
    re.compile(rf"\b\d{{1,5}}[A-Za-z]?,? (?:{_CAP} ){{1,4}}{_KIND}(?![\w])"),
    re.compile(r"(?i)\b(?:flat|apt\.?|apartment|villa|building|bldg\.?|house|unit|suite)\s?(?:no\.?|number|#)?\s?\d+[A-Za-z]?\b"),
    re.compile(r"(?i)\bP\.? ?O\.? ?Box:?\s?(?:no\.? ?)?\d+"),
    re.compile(r"\b(?:Al[ -]?)?[A-Z][a-z]+ (?:District|Dist\.|Neighborhood|Neighbourhood|Compound|[Dd]istrict|[Dd]ist|[Nn]eighbou?rhood)\b"),
    re.compile(rf"\b\d{{1,4}}/\d{{1,4}}(?:-?[A-Za-z])?,? (?:{_CAP} ){{1,3}}(?:Nagar|Colony|Layout|Road|Street|Lane|Block|Garden|Apartments?|Towers?|Vihar|Marg|Puram|Enclave|Extension)\b"),
    re.compile(r"(?i)\b\d{1,2}(?:st|nd|rd|th) (?:cross|main|lane|street|avenue)(?: (?:road|street|rd|st))?\b"),
    re.compile(r"(?i)\b(?:postal code|post ?code|zip(?: code)?)\s?(?:is|:)?\s?\d{5}(?:-\d{4})?\b"),
    re.compile(r"(?i)\b(?:street|road)(?: no\.?)? \d{1,4}[a-z]?\b"),
    re.compile(rf"(?i)\b(?:no\.? ?)?\d{{1,5}}[a-z]?,? (?:(?!{_PLAIN}\b)[a-z][a-z'-]+ ){{1,3}}(?:street|st|road|rd|avenue|ave|lane|ln|blvd|boulevard|crescent)\b(?!')\.?"),
    re.compile(r"(?i)\b(?:al|el)[ -][a-z]+ (?:district|compound|neighbou?rhood|quarter)\b"),
    re.compile(r"(?<![\w-])[A-ZÄÖÜ][\wäöüß-]{0,40}(?:stra(?:ß|ss)e|str\.) ?\d{1,4}[a-z]?\b"),
    re.compile(r"(?i)\bh(?:ouse)?\.? ?no\.? ?\d[\w/-]*"),
    re.compile(rf"\b(?:{_STATES}) (\d{{5}}(?:-\d{{4}})?)\b"),
    re.compile(r"\b\d{1,4},? (?:[Rr]ue|[Aa]venue|[Vv]ia|[Cc]alle|[Bb]oulevard) (?:(?:de|des|du|la|le|del|della|al|el) ){0,2}[A-Z]\w+"),
    re.compile(r"(?i)\b[a-z]{1,2}\d[\da-z]? \d(?!st\b|nd\b|rd\b|th\b|pm\b|am\b|kg\b|km\b|cm\b|mm\b|gb\b|mb\b|tb\b)[a-z]{2}\b"),
    re.compile(r"https?://(?:maps\.app\.goo\.gl|goo\.gl/maps|(?:www\.)?google\.[a-z.]{2,6}/maps|maps\.google\.[a-z.]{2,6}|maps\.apple\.com|waze\.com/ul)[^\s<>\"')]*"),  # a pin on a map
    re.compile(r"(?<![\d.])-?\d{1,2}\.\d{4,8}°?[, ]{1,3}-?\d{1,3}\.\d{4,8}(?![\d.])"),
    re.compile(r"\b(?:[A-Z][a-z]+ ){1,3}(?:Residency|Residences?|Apartments)\b"),
    re.compile(r"\bAl[ -][A-Z][a-z]+(?=,? (?:Riyadh|Jeddah|Dammam|Khobar|Makkah|Mecca|Madinah|Medina|Dhahran|Jubail|Taif|Abha|Tabuk|Buraidah|Dubai|Doha|Kuwait|Sharjah)\b)"),
    re.compile(r"\b(?:hayy?|Hayy?) [Aa]l[ -]?\w+"),
]
STREET_EN = re.compile(rf"(?<![\w'.-])(?:{_CAP} ){{1,4}}(?:Street|St\.|Road|Rd\.?|Avenue|Ave\.?|Lane|Boulevard|Blvd\.?)(?![\w])")
WEAK_EN = re.compile(r"(?i)\b(?-i:(?:(?:Staff|Labou?r|Workers?'?|Company|Nurses?'?|Students?'?|Family) )?(?:Housing|Accommodation|Camp|Compound|Dormitory|Barracks)(?= (?:Block|Building|Room|Unit|No|Tower|Floor|\d))(?: \d{1,4})?|(?:First|Second|Third|1st|2nd|3rd|New|Old) Industrial (?:City|Area)|(?:[A-Z][a-z]+ ){1,3}(?:Center|Centre|Towers?|Plaza|Building|Mall|Residences?|Complex|Hills|Nagar|Colony|Enclave|Village|(?:Industrial |Business |Trading )?(?:Estate|Park)|Free Zone(?: (?:North|South|East|West))?|Industrial (?:City|Area)))\b|\b(?:warehouse|hall|shop|lane|road|floor|room|block|tower|gate|level|office|building|villa|plot|sector|phase)\s?(?:no\.?|#)?\s?(?:\d+[A-Z]?|(?-i:[A-Z])-?\d*)\b|\bno\.? \d{1,4}\b|\b\d{1,2}(?:st|nd|rd|th) floor\b|\b(?-i:Al[ -][A-Z][a-z]+)\b")
CITY_CODE = re.compile(r"(?i)(?:hyderabad|mumbai|delhi|bangalore|bengaluru|chennai|pune|kolkata|lahore|karachi|islamabad|dhaka|kochi|kerala|ahmedabad|jaipur|lucknow|surat|coimbatore|rawalpindi|faisalabad|multan|peshawar|chittagong|colombo|kathmandu|nairobi|lagos|accra|cairo|amman|muscat|manila|makati|istanbul|ankara|casablanca|rabat|tunis|مسقط|القاهرة|عمان|اسطنبول|الدار البيضاء|riyadh|jeddah|dammam|khobar|makkah|mecca|madinah|medina|dhahran|jubail|taif|abha|tabuk|buraidah|hail|jazan|الرياض|جدة|جده|الدمام|الخبر|مكة|المدينة|الظهران|الجبيل|الطائف|أبها|ابها|تبوك|بريدة|حائل|جازان)[ ,،-]{1,3}(\d{5,6}(?:-\d{4})?|PC ?\d{3})(?!\d)")
SHORT_ADDRESS = re.compile(r"(?<![A-Za-z0-9_])[A-Z]{4} ?\d{4}(?![\w])")
SHORT_WORD = re.compile(r"(?i)deliver|\bship|\bsend\b|courier|parcel|package|replacement|شحن|[أا]رسل|طرد|مندوب|\bdrop\b|pick ?up|location|توصيل|موقع|سكن|عنوان|address|الوطني")
BETWEEN = re.compile(r"[\s،,.–/-]{0,4}(?:و|في |رقم |ب|ل)?")
PUBLIC_ROAD = re.compile(r"الملك|الأمير|الامير|King |Prince ")


def _places(t: str) -> Iterator[tuple[int, int]]:
    strong = [m.span(m.lastindex or 0) for p in STRONG_AR + STRONG_EN for m in p.finditer(t)]
    strong += [m.span(1) for m in CITY_CODE.finditer(t)]
    strong += [m.span() for m in SHORT_ADDRESS.finditer(t) if SHORT_WORD.search(t, max(0, m.start() - 45), m.start())]
    weak = [m.span(m.lastindex or 0) for m in WEAK_AR.finditer(t)] + [m.span() for m in WEAK_EN.finditer(t)]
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


def _latin(c: str) -> bool:
    return c.isascii() and c.isalnum()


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
        if kind in {"secret", "birthdate", "plate"} and a < b:  # a code glued to half a word could not be put back
            while a > 0 and _latin(t[a - 1]) and _latin(t[a]) and not taken[a - 1]:
                a -= 1
            while b < len(t) and _latin(t[b]) and _latin(t[b - 1]) and not taken[b]:
                b += 1
        if a < b and not any(taken[a:b]):
            taken[a:b] = b"\1" * (b - a)
            found.append(Found(kind, *folded.span(a, b), t[a:b], part))

    for a, b in _secrets(t):
        take("secret", a, b)
    for a, b in _births(t):
        take("birthdate", a, b)
    for a, b in _plates(t):
        take("plate", a, b)
    machines = list(_machines(t))
    for kind, a, b in machines:
        if kind != "username":
            take(kind, a, b)
    for kind, a, b in _numbers(t):
        take(kind, a, b)
    for kind, a, b in machines:
        take(kind, a, b)
    for a, b in _places(t):
        for run in re.finditer(b"\0+", taken[a:b]):  # a code in the middle must not let the rest of the address go
            start, end = a + run.start(), a + run.end()
            while start < end and not t[start].isalnum():
                start += 1
            while end > start and not (t[end - 1].isalnum() or t[end - 1] == "."):
                end -= 1
            if (start, end) == (a, b) or re.search(r"\w{2}", t[start:end]):
                take("address", start, end)
    for part in find_names(t, seen):
        take("person", part.start, part.end, part)
    return sorted(found, key=lambda f: f.start)


__all__ = ["Folded", "Found", "find"]
