"""Finding people's names with a word list and the words around them. No model, so it can be read and argued with."""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cache
from importlib import resources
from zlib import crc32

from .text import is_arabic, key


@dataclass(frozen=True)
class Known:
    person: int  # the same number for every spelling of one name, in both scripts
    group: str  # woman, man, family, western-first, western-family
    everyday: bool  # also an ordinary word
    arabic: str
    latin: str


@cache
def lexicon() -> dict[str, Known]:
    found: dict[str, Known] = {}
    group = ""
    lines = resources.files("sitara").joinpath("names.txt").read_text("utf-8").splitlines()
    for number, line in enumerate(lines):
        if line.startswith("["):
            group = line.strip("[]")
        elif "|" in line and not line.startswith("#"):
            sides = [side.split() for side in line.split("|")]
            usual = [side[0].lstrip("~") if side else "" for side in sides]
            for word in sides[0] + sides[1]:
                entry = Known(number, group, word.startswith("~"), usual[0], usual[1])
                found.setdefault(key(word), entry)
    return found


def words(text: str) -> frozenset[str]:
    return frozenset(key(w) for w in text.split())


# Words that show a name comes next. After the first kind even an unknown word is taken as a name.
TITLE = words("""الدكتور الدكتوره دكتور دكتوره الاستاذ الاستاذه استاذ استاذه المهندس المهندسه السيد السيده الاخ الاخت الشيخ الشيخه
    اسمي اسمه اسمها البروفيسور الكابتن د م أ أ.د mr mrs ms miss dr prof professor eng engr sir madam""")
FEMALE_TITLE = words("الدكتوره دكتوره الاستاذه استاذه المهندسه السيده الاخت الشيخه اسمها الموظفه العميله المريضه الطالبه المستاجره ام بنت mrs ms miss")
ROLE = words("""الموظف الموظفه العميل العميله المريض المريضه المستاجر المستاجره الطالب الطالبه المدير المديره المدعو المدعوه المؤجر
    جدي جدتي السواق الشغاله الخادمه خطيبي خطيبتي حماتي عمي مرت roommate boss neighbour neighbor landlord nephew niece uncle aunt cousin
    اخو اخت زوج زوجه ابنه ولد خال خاله عم عمه صديق صديقه زميل زميله الحارس المعلم المعلمه المحاسب المحاسبه الممرض الممرضه السكرتيره المشرف
    المشرفه المراجع المراجعه العامل العامله السائقه المواطن المواطنه المقيم النقيب العقيد الرائد اللواء الكاتب الطبيب الطبيبه الباحث الباحثه
    المتقدم المتقدمه المرشح المرشحه الضيف الراكب المرسل الوالد الوالده زميلي زميلتي صديقي صديقتي اخوي اخي اختي ولدي ابني بنتي ابنتي زوجي زوجتي عمي عمتي خالي خالتي جاري جارتي امي ابوي انا اني
    ابو ام ابا ابي باسم يا عزيزي عزيزتي الاسم المستفيد السائق المندوب المحامي المقاول الكفيل حق مع عند
    dear hi hey hello name named patient guest tenant client customer colleague friend manager teacher driver doctor
    brother sister son daughter wife husband cc attn contact from to by with and for ask tell told met call""")
OPEN_LATIN = words("dear hi hey hello name named patient guest tenant client customer colleague cc attn")
TITLE_BEFORE_NAME = words("السيد السيده باسم الشيخ الشريف القاضي الخطيب")  # titles that are also names: a title when a name follows
LOWER_WORDS = words("""said rehab lama nada martin salem rose grace faith dean dale grant drew frank jack robin tiffany mercy cherry dawn
    crystal amber heather hazel misty penny sandy sunny rocky buddy basil angel lance miles chase chance pierce wade norm gene duke earl carol
    marina gloria florence sage iris jade pearl opal melody harmony destiny trinity autumn stuart clay reed cliff glen heath forest woody
    dusty randy rusty chuck skip buck hans pascal julia ruby swift kotlin perl anand prakash asha maya usha varun""")  # only a name with a capital letter
JOIN = words("بن بنت ابن آل bin bint ibn abu al el de dela del la van von der da dos san st")
# "علي" is a name, and also "on me". After these words it is the second.
ON_ME = words("""رد ردت ردوا يرد ترد سلم اتصل دخل طلع زعل يجب لازم واجب صعب سهل حرام غصب يطلع تطلع مر حسبت انخصم خصم خصموا يخصم سجلوا تاخر
    تاخرت اقترح اقترحت طلب عرض اشر قل قال وفر يوفر عندي لي ضحك كذب عتب يعز تعز وصلني حق دين باقي ما لا ليس اللي الذي التي فرض يطلب صار ارد يصرف""")
SPEAKS = words("said says asked asks told tells called calls wants needs wrote sent replied joined left thinks agreed will is was has")
PLACE_BEFORE = words("""النبي الرسول سيدنا الملك الملكه الامير الاميره الامام جامعه بجامعه مستشفى بمستشفى مطار بمطار مدرسه مسجد جامع شركه بنك مصرف مؤسسه مدينه
    محل مطعم حديقه ميدان ملعب نادي معرض برج king queen prince princess saint lake mount port san fort university ibn""")
PLACE_AFTER = words("""university hospital airport street road avenue bank school college mosque city district inc ltd llc group company
    industries industrial center centre foundation museum park tower towers stadium restaurant hotel mall corp solutions systems
    county bay island beach bridge station prize award algorithm theorem law machine test للتجاره للمقاولات القابضه""")
FAMOUS = tuple(key(n) for n in """صلاح الدين الأيوبي|صلاح الدين|ابن سينا|ابن خلدون|ابن رشد|ابن بطوطة|الخوارزمي|هارون الرشيد|نجيب محفوظ|طه حسين|خالد بن الوليد
عمر بن الخطاب|علي بن أبي طالب|عثمان بن عفان|أبو بكر الصديق|طارق بن زياد|عمر المختار|أحمد شوقي|محمود درويش|غازي القصيبي|جبران خليل جبران
Alan Turing|Florence Nightingale|Albert Einstein|Isaac Newton|Marie Curie|Ada Lovelace|Charles Darwin|Nikola Tesla|Steve Jobs|Bill Gates
Elon Musk|William Shakespeare|Jane Austen|Charles Dickens|George Washington|Abraham Lincoln|Nelson Mandela|Martin Luther King
Mahatma Gandhi|Leonardo da Vinci|Naguib Mahfouz|Khalil Gibran|Kahlil Gibran|Ibn Battuta|Ibn Khaldun|Omar Khayyam|Agatha Christie""".replace("\n", "|").split("|"))

NOT_NAMES = words("""وجود بوجود روي روى رايت سكوت بقول اذا نسبا رضاعا شيخنا دليل بني لي له لك لنا به بي سعاده رييس رييسه بريدي ايميلي بارك هاني aws i the a an it he she we you they this that my your our his her their is are was am be not no yes ok please thanks thank regards
    best kind warm sincerely yours dear hi hello hey sir madam team all everyone hiring customer support manager hr admin service sales
    registrar dean professor editor recruiter landlord neighbour neighbor resident residents passenger sirs both everybody colleague colleagues
    monday tuesday wednesday thursday friday saturday sunday january february march april may june july august september october november
    december riyadh jeddah dammam khobar mecca makkah medina madinah dubai qatar kuwait bahrain oman saudi arabia egypt london paris
    victoria charlotte sydney doha jubail taif abha tabuk phone mobile email mail address id iqama iban card order invoice date subject
    re fw note and or but if when where what who how why which from to for with at in on of by as so then also can could will would
    should have has had do does did just very applying attached attaching here there there's i'm i've it's writing sure looking working
    unable available interested happy sorry glad trying new old good sir/madam hiringmanager attention name project department street
    road building flat apartment villa api key token password pin otp http https www com python java english arabic islam muslim
    room meeting report urgent confirmed total amount paid unpaid senior junior engineer nurse accountant director officer analyst
    الى من في على عن مع هذا هذه ذلك التي الذي ان لا ما لم لن قد هو هي هم نحن انت كان كانت يكون قال قالت ذكر طلب ارسل راح جاء جا
    يقول تقول يبي تبي ابي ابغى محتاج محتاجه موظف موظفه طالب طالبه عضو مدير مديره حاليا اليوم امس بكره الان الحين مره جدا كل بعض
    المدير المحترم المحترمه الفاضل الفاضله الكريم الكريمه الرئيس الوزير الموقر العزيز العزيزه العميل العميله الموظف الموظفه اللي
    السعودي السعوديه العربي العربيه الثاني الثانيه الثالث الاول الاولى الحالي الماضي القادم التالي السابق اليومي الشهري السنوي
    الرسمي النهائي الشخصي الاساسي الرئيسي الوطني المحلي الدولي الداخلي الخارجي الطبي المالي البنكي الالكتروني الحقيقي الاصلي
    لدينا قابل قابلت زار زرت كلم كلمت راسل راسلت سلم سلمت اتصل وافق رفض وقع حضر غادر وصل وصلت دفع استلم شكر قدم اخبر اخبرت سال سالت
    رد كتب حول انا عائله عايله قبيله منزل بيت راتب مكتب سياره حساب ملف رساله قضيه عقد اسم لقب ولد بنت ابن اعطى عطيت شفت رحت
    الجامعي الدراسي الوظيفي القانوني التجاري البريدي السكني الاضافي الاجمالي الكلي الجزئي المهني العلمي ظبي عريش اللي هنا هناك
    رقم رقمه رقمها رقمي جوال جواله جوالها هاتف بريد عنوان هويه اقامه والله يعني طيب شكرا مرحبا اهلا سلام السلام عليكم صباح مساء""")

WORD = re.compile(
    r"عبد ال[ء-ي]+|(?:نور|صلاح|علاء|عز|سيف|شمس|بهاء|جمال|حسام|محي|تقي|ضياء|عماد|فخر|كمال|خير|شهاب|ناصر) الدين|(?:رفيق|نور|سيف|شمس|عز|شفيق|نظر|فخر|رشيد) الإسلام|ضيف الله|[ء-ي]+"
    r"|\b[Aa]bd(?:[aeu]l)?[ -](?:[AaEe]l[ -]?)?[A-Z][a-z]+|\b(?:[AaEe]l|AL|EL)[ -][A-Z][A-Za-z]+"
    r"|\b(?:O|D)'[A-Z][a-z]+|[A-Za-zÀ-ÖØ-öø-ɏ]+"
)
NISBA = re.compile(r"ال[ء-ي]{2,}ي$")
GAP = re.compile(r" {1,2}$")
LATIN_FAMILY = re.compile(r"(?:Al|El|AL|EL)-[A-Z][A-Za-z]{2,}$")


@dataclass
class Word:
    start: int
    end: int
    text: str
    key: str
    arabic: bool
    known: Known | None = None
    near: bool = False  # only a space between this word and the one before
    glued: int = 0  # attached Arabic letters at the front, such as "and" or "for"
    name: bool = False
    joined: bool = False  # the same name continues from the word before

    @property
    def strong(self) -> bool:
        if self.known is None or self.known.everyday:
            return False
        if not self.arabic and self.text.isupper() and len(self.text) <= 3:
            return False  # AWS, not Aws
        if self.arabic or self.text[0].isupper():
            return True  # without a capital, an English surname is usually a word: reed, weaver, wells
        return len(self.text) >= 4 and self.key not in LOWER_WORDS and self.known.group != "western-family"

    @property
    def title_case(self) -> bool:
        return self.arabic or self.text[0].isupper()


@dataclass
class Part:
    """One word of a name, ready to be swapped."""

    start: int
    end: int
    known: Known | None
    family: bool
    woman: bool
    starts: bool


def _split(text: str) -> list[Word]:
    known = lexicon()
    found: list[Word] = []
    last = 0
    for m in WORD.finditer(text):
        start, end = m.span()
        raw = m.group()
        arabic = is_arabic(raw)
        glued = 0
        entry = known.get(key(raw))
        if entry is None and arabic and key(raw) not in NOT_NAMES:
            for cut in (1, 2):
                front, rest = raw[:cut], raw[cut:]
                if key(rest) in NOT_NAMES:  # "and my mail" is not "with Reddy"
                    break
                if not re.fullmatch(r"[وف]?[بلك]?", front) or len(rest) < 3:
                    continue
                if rest.startswith("ل") and front.endswith("ل") and (hit := known.get("ا" + key(rest))):
                    entry, glued = hit, cut  # "for the X": the article lost its first letter
                    break
                if hit := known.get(key(rest)):
                    entry, glued = hit, cut
                    break
        if entry is None and arabic and raw.endswith((" الدين", " الإسلام", " الله")):
            entry = Known(10**6 + crc32(key(raw).encode()), "man", False, raw, "")  # "نور الدين", "رفيق الإسلام"
        near = bool(found) and GAP.fullmatch(text[last:start]) is not None
        found.append(Word(start + glued, end, raw[glued:], key(raw[glued:]), arabic, entry, near and not glued, glued))
        last = end
    return found


def _unknown_ok(w: Word) -> bool:
    """Could this unlisted word be a name, given that something before it says so?"""
    if w.key in NOT_NAMES or w.key in TITLE or w.key in ROLE or len(w.key) < 3:
        return False
    if w.arabic:
        return not w.text.startswith(("ال", "لل", "وال", "بال")) or NISBA.match(w.text) is not None
    return w.text[0].isupper() and (len(w.text) < 2 or not w.text.isupper() or len(w.text) > 3)


INITIAL = re.compile(r"(?<![\w.])[A-Z]\. ?(?=[A-Z][a-z]{2})([A-Z][a-z]+)")


def _labelled(text: str, ws: list[Word], i: int) -> bool:
    """Does this name begin a field or a line, or follow a title?"""
    while i and ws[i].joined:
        i -= 1
    return re.search(r"(?:^|[:\n|])\s*$", text[max(0, ws[i].start - 4) : ws[i].start]) is not None or (i > 0 and ws[i - 1].key in TITLE)


def _first_name_shape(w: Word) -> bool:
    if w.arabic:  # not something that reads like a verb
        return _unknown_ok(w) and not w.text.startswith(("ال", "ي", "ت", "ن", "است")) and not w.text.endswith(("ت", "وا", "ه", "ها", "نا"))
    return _unknown_ok(w)


def find_names(text: str, seen: frozenset[str] = frozenset()) -> list[Part]:
    """`seen` holds names already hidden earlier in the conversation; they count without further proof."""
    ws = _split(text)
    famous = _famous(text)

    def cue(i: int) -> str:
        """The word before, if only a space, a full stop or a colon separates them."""
        if i == 0:
            return ""
        between = text[ws[i - 1].end : ws[i].start - ws[i].glued]
        word = ws[i - 1].key
        if word not in TITLE | ROLE and word[:1] in "وفبلك" and word[1:] in TITLE | ROLE:
            word = word[1:]
        return word if re.fullmatch(r"[ \t]*[.:،,]?[ \t]*[\"'«“]?", between) else ""

    def blocked(i: int) -> bool:
        j = i
        while j > max(0, i - 6) and ws[j].near and ws[j - 1].key not in PLACE_BEFORE and (ws[j - 1].known or ws[j - 1].key in JOIN):
            j -= 1
        before = ws[j - 1].key if j > 0 and (ws[j].near or ws[j].glued) else ""
        k = i
        while k + 1 < min(len(ws), i + 7) and ws[k + 1].near and (ws[k + 1].known or ws[k + 1].key in JOIN):
            k += 1
        after = ws[k + 1].key if k + 1 < len(ws) and ws[k + 1].near and ws[k + 1].title_case else ""
        return before in PLACE_BEFORE or after in PLACE_AFTER or any(a <= ws[i].start < b for a, b in famous)

    off = [blocked(i) for i in range(len(ws))]
    for i, w in enumerate(ws):
        if off[i]:
            continue
        before = cue(i)
        if (w.key == key("علي") and before in ON_ME) or re.match(r" *(?:صلى الله|ﷺ|رضي الله|عليه السلام)", text[w.end : w.end + 24]):
            off[i] = True
        elif w.known and (w.strong or w.key in seen):
            w.name = True
        elif (w.key in PLACE_BEFORE or w.key in PLACE_AFTER) and before not in TITLE:
            continue
        elif w.known and w.key in NOT_NAMES:
            continue
        elif w.key in TITLE_BEFORE_NAME and i + 1 < len(ws) and ws[i + 1].near and (ws[i + 1].known or ws[i + 1].key in TITLE):
            off[i] = True
        elif w.known and (before in TITLE or before in ROLE):
            w.name = w.title_case or before in TITLE
        elif w.known and not w.arabic and w.title_case and not w.known.group.endswith("family") and i and before and before not in {"in", "of", "the", "on", "at", "this", "last", "next"}:
            w.name = w.key not in NOT_NAMES and not text[max(0, w.start - 8) : w.start].rstrip().endswith((".", "!", "?", ":"))
        elif not w.known and _unknown_ok(w):
            bare_letter = len(before) == 1 and "." not in text[w.start - 2 : w.start]  # "م" alone is not a title, "م." is
            if (before in TITLE and not bare_letter) or (before in OPEN_LATIN and not w.arabic) or w.key in seen:
                w.name = True
            elif before == key("ابو") and w.arabic and not w.text.startswith("ال"):
                w.name = True
            elif not w.arabic and LATIN_FAMILY.match(w.text):
                w.name = True
        if not w.name and w.known and not w.arabic and w.title_case and w.key not in NOT_NAMES and w.known.group != "family":
            n = ws[i + 1] if i + 1 < len(ws) and ws[i + 1].near else None  # "Grace Whitmore": a listed first name, then any capital
            w.name = n is not None and not n.arabic and n.title_case and (n.known is not None or _unknown_ok(n)) and n.key not in NOT_NAMES
            w.name = w.name or (n is not None and n.key in SPEAKS and w.key not in LOWER_WORDS - {"grace", "dean", "dale", "rose", "faith"})
    for i in range(1, len(ws) - 1):  # "grace dela cruz", "نور بنت حسن": two listed names tied together are a name in any case
        if ws[i].key in JOIN and ws[i].near and ws[i + 1].near and ws[i - 1].known and ws[i + 1].known and not off[i - 1]:
            ws[i - 1].name = ws[i].name = ws[i + 1].name = ws[i].joined = ws[i + 1].joined = True
    for m in INITIAL.finditer(text):  # "L. Whitfield"
        for w in ws:
            if w.start == m.start(1) and _unknown_ok(w):
                w.name = True
    _introductions(text, ws)
    _spread(text, ws, off)
    return _parts(ws)


def find_doubtful(text: str, hidden: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Words that might be names but have nothing near them to prove it. The page asks the person about these."""
    famous = _famous(text)
    doubtful = []
    for w in _split(text):
        if any(a < w.end and w.start < b for a, b in hidden + famous) or w.key in NOT_NAMES or w.key in PLACE_AFTER | PLACE_BEFORE:
            continue
        opens = re.search(r"(?:^|[.!?:\n\"“(\[*#>-])\s*$", text[max(0, w.start - 8) : w.start]) is not None
        if w.known and w.title_case and not (w.arabic and w.glued):
            doubtful.append((w.start, w.end))
        elif not w.arabic and not w.known and not opens and len(w.text) > 3 and w.text[0].isupper() and w.text[1:].islower():
            doubtful.append((w.start, w.end))
    return doubtful


def _famous(text: str) -> list[tuple[int, int]]:
    spans = []
    low = text.lower().translate(str.maketrans("أإآة", "اااه"))
    for name in FAMOUS:
        pattern = r"\W?".join(name)
        spans += [m.span() for m in re.finditer(pattern, low)]
    return spans


INTRODUCED = re.compile(
    r"(?im)(?:\bmy name(?:'s| is)|\bname\s*:(?!\s*[\w-]+-)|\bnamed|\bsigned by|\bthis is(?= [A-Z])|\bi am(?= [A-Z])|\bi'm(?= [A-Z])|اسمي|الاسم(?: الكامل)?\s*:|^(?:\[?\d{1,2}:\d{2}(?: ?[ap]m)?\]? ?)(?=[^\W\d]+(?: [^\W\d]+)?:))\s*"
)
SIGNED = re.compile(r"(?i)(?:regards|sincerely|thanks|thank you|cheers|best|yours|faithfully|تحياتي|التحيه|التحية|شكرا|تقديري|الاحترام|المخلص|المخلصه)[,،.!]?\s*\n+\s*")


def _introductions(text: str, ws: list[Word]) -> None:
    """After "my name is", in a chat log or under "Regards", take up to four words even if none is on the list."""
    for pattern, loose in ((INTRODUCED, True), (SIGNED, False)):
        for m in pattern.finditer(text):
            capital_only = not loose or m.group().strip().lower() in {"this is", "i am", "i'm", "named", "name:"}
            taken = 0
            for w in ws:
                if w.start - w.glued < m.end():
                    continue
                if taken and not w.near or not taken and w.start - w.glued > m.end() + 6 or taken == 4:
                    break
                if w.key in TITLE and not taken:
                    continue
                if w.key in NOT_NAMES or (w.key in ROLE and w.key not in JOIN) or (capital_only and not (w.arabic or w.text.istitle() or w.known)):
                    break
                if w.arabic and taken and not w.known and not NISBA.match(w.text) and w.key not in JOIN and ":" not in m.group():
                    break
                w.name = True
                w.joined = taken > 0
                taken += 1


def _spread(text: str, ws: list[Word], off: list[bool]) -> None:
    """Let one sure name vouch for its neighbours."""
    for _ in range(3):
        for i, w in enumerate(ws):
            if not w.name:
                continue
            j = i + 1
            if j < len(ws) and ws[j].near and ws[j].key in JOIN and j + 1 < len(ws) and ws[j + 1].near:
                if ws[j + 1].known or _unknown_ok(ws[j + 1]) or ws[j + 1].key in JOIN:
                    ws[j].name = ws[j].joined = True
                    ws[j + 1].name = ws[j + 1].joined = True
            elif j < len(ws) and ws[j].near and not ws[j].name and not off[j]:
                n = ws[j]
                same_script = n.arabic == w.arabic
                if same_script and n.known and (n.title_case or not w.title_case):
                    n.name = n.joined = True
                elif same_script and n.arabic and NISBA.match(n.text) and n.key not in NOT_NAMES:
                    n.name = n.joined = True
                elif same_script and n.arabic and n.text.startswith("ال") and n.key not in NOT_NAMES and _labelled(text, ws, i):
                    n.name = n.joined = True  # "Landlord: Abdulmohsen Alrajeh". In running text this would be an ordinary noun.
                elif same_script and not n.arabic and w.title_case and _unknown_ok(n) and len(n.text) > 1:
                    n.name = n.joined = True
            elif j < len(ws) and ws[j].near and ws[j].name:
                ws[j].joined = True
            if i and w.near and not ws[i - 1].name and ws[i - 1].known and not off[i - 1] and ws[i - 1].key not in NOT_NAMES and ws[i - 1].arabic == w.arabic and ws[i - 1].title_case:
                ws[i - 1].name = w.joined = True
            if i > 1 and w.near and ws[i - 1].near and ws[i - 1].key in JOIN and ws[i - 2].known and not off[i - 2] and ws[i - 2].title_case:
                ws[i - 2].name = ws[i - 1].name = ws[i - 1].joined = w.joined = True  # "Adel bin Fahad"
            before = ws[i - 1] if i and w.near else None  # "Rodel Bautista", "أسيل الغامدي": an unlisted first name, then a sure family name
            if before and not w.arabic and w.strong and w.title_case and not w.joined and not before.known and not before.arabic and _first_name_shape(before):
                if not re.search(r"(?:^|[.!?:\n\"“(*-])\s*$", text[max(0, before.start - 8) : before.start]):
                    before.name = w.joined = True  # "Copy Waqas Ahmed": not when the unlisted word opens the sentence
            sure_family = w.known is not None and w.known.group.endswith("family") and not w.known.everyday
            if before and sure_family and not w.joined and not before.known and before.arabic == w.arabic and _first_name_shape(before):
                before.name = w.joined = True
            for a, b in ((i, i + 1), (i - 1, i)):  # "Sultan and Mishari", "Reem, Amal"
                if 0 <= a and b < len(ws):
                    there = b if a == i else a
                    other = ws[there]
                    gap = text[ws[a].end : ws[b].start]
                    if other.known and not other.name and not off[there] and other.title_case and other.key not in NOT_NAMES and re.fullmatch(r"\s*(?:[،,/&]\s*و?|\sو)|\s*[,/&]\s*", gap):
                        other.name = other.arabic == w.arabic
        sure = {w.key for w in ws if w.name and w.key not in JOIN}
        for i, w in enumerate(ws):
            if w.key in sure and not w.name and not off[i] and w.title_case and w.key not in NOT_NAMES:
                w.name = True


def _parts(ws: list[Word]) -> list[Part]:
    parts: list[Part] = []
    for i, w in enumerate(ws):
        if not w.name or (w.key in JOIN and w.known is None):
            continue
        woman = i > 0 and ws[i - 1].key in FEMALE_TITLE
        if w.known:
            family = w.known.group.endswith("family")
            woman = w.known.group == "woman"
        else:
            last = not (i + 1 < len(ws) and ws[i + 1].name and ws[i + 1].joined)
            titled = i > 0 and ws[i - 1].key in {"mr", "mrs", "ms", "dr", "prof"}
            family = bool(NISBA.match(w.text) or re.match(r"[AaEe]l[- ]", w.text)) or (last and (w.joined or titled))
        parts.append(Part(w.start, w.end, w.known, family, woman, not w.joined))
    return parts
