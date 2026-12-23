"""Finding people's names with a word list and the words around them. No model, so it can be read and argued with."""
from __future__ import annotations

import re
from bisect import bisect_left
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
    lines = resources.files("cloak").joinpath("names.txt").read_text("utf-8").splitlines()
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
    اسمي اسمه اسمها البروفيسور الكابتن د م أ أ.د mr mrs ms miss dr prof professor eng engr sir madam auntie aunty uncle coach captain capt sgt pastor sheikh sheikha""")
FEMALE_TITLE = words("الدكتوره دكتوره الاستاذه استاذه المهندسه السيده الاخت الشيخه اسمها الموظفه العميله المريضه الطالبه المستاجره ام بنت mrs ms miss")
ROLE = words("""عمتك عمتي عمته عمتها خالتك خالته خالتها عمك عمه عمها خالك خاله خالها اخوك اخوه اخوها اختك اخته اختها ولدك ولده ولدها بنتك بنته بنتها ابنك ابنها جارك جاركم صديقك صاحبك صاحبي صاحبتي زوجتك زوجك زميلك مديرك امك ابوك ربيعي خويي السباك الكهربائي النجار الحلاق الطباخ المدرب المدربه الخياط الخياطه البواب الميكانيكي الدهان الحداد المزارع الخباز الجزار الصيدلي المربيه الطباخه الكوافيره المصور المصوره المترجم المترجمه
    معك معكم معاك معاكم السمسار الوسيط البائع البائعه المالك المالكه الكاشير الجار الجاره جاري جارتي جارنا جارتنا سباك كهربائي نجار mom mum dad mother father brother sister wife husband son daughter fiance fiancee landlady plumber
    electrician driver nanny tutor dentist accountant lawyer العم العمه الموظف الموظفه العميل العميله المريض المريضه المستاجر المستاجره الطالب الطالبه المدير المديره المدعو المدعوه المؤجر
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
    dusty randy rusty chuck skip buck hans pascal julia ruby swift kotlin perl anand prakash asha maya usha varun clementine felicity constance elif magnus theo rubel gill valencia burton""")  # only a name with a capital letter
JOIN = words("بن بنت ابن آل ابو ابي بو ولد ديلا دي دا دو فان فون bin bint ibn abu al el de dela del la van von der da dos san st ul ur")
# "علي" is a name, and also "on me". After these words it is the second.
ON_ME = words("""يدق دق دقت دقوا تدق دقي يكلم رن يرن احول حول حولت يحول رد ردت ردوا يرد ترد سلم اتصل دخل طلع زعل يجب لازم واجب صعب سهل حرام غصب يطلع تطلع مر حسبت انخصم خصم خصموا يخصم ينطبق تنطبق انطبق ينقص نزل نزلت ضاع يبان واضح سجلوا تاخر
    تاخرت اقترح اقترحت طلب عرض اشر قل قال وفر يوفر عندي لي ضحك كذب عتب يعز تعز وصلني حق دين باقي ما لا ليس اللي الذي التي فرض يطلب صار ارد يصرف""")
ON_ME_BEFORE = words("""الله دين ديون ان اني انه قسط اقساط مخالفه مخالفات غرامه مبلغ فلوس رسوم فاتوره فواتير التزامات التزام شرط الشرط
    شروط واجب واجبات حق اليوم بكره كثير شوي باقي ضغط قرض اختبار اختبارات ايجار بسرعه الموضوع الامر الوضع تكاليف مصاريف وعلى وانا كل ما لو اذا""")
TELL = words("tell ask told asked met thank remind invite message text ping dm call email")  # then a capital: probably somebody
HAND = words("send give forward hand show reply talk speak report sent gave forwarded handed spoke wrote write")  # "... it to X"
GREET = words("hi hey hello dear tell ask thanks thank told met")
SAID = words("said says asked told replied agreed thinks wants wrote called signed resigned texted emailed phoned insisted refused promised forgot complained apologised apologized")
CALL_AR = words("""كلم كلمت كلمي كلمني كلمنا كلمتني دق دقيت اتصلت اتصلي اسال اسالي اسالوا عط عطي اعطي اعطت عطيت اهدي خبر خبري خبرت بلغ بلغي بلغت شفت شكرت قابلت راسلت راسلي ارسلي
    عطوا سلموا سلمي ذكر ذكري عزمت عزمنا زرنا زرت""")  # after these, a name that is also a word is taken as a name
SAID_AR = words("يقول تقول قال قالت يبي تبي يبغى تبغى راح راحت جا جات جت جاء جاءت اتصل اتصلت ارسل ارسلت طلب طلبت سال سالت رد ردت كلمني كلمتني وافق وافقت سافر سافرت تخرج تخرجت يحتاج تحتاج غاب غابت حضر حضرت داوم داومت وصل وصلت تعب تعبت مرض مرضت نسي نسيت كتب كتبت دفع دفعت استلم استلمت وقع وقعت")
KINSHIP = words("mother father mom mum dad husband wife son daughter brother sister cousin nephew niece uncle aunt friend colleague boss manager neighbour neighbor roommate teacher tutor doctor driver nanny baby fiance fiancee")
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
Tim Cook|Neil Armstrong|Buzz Aldrin|Marie Curie|Isaac Newton|Charles Darwin|Nikola Tesla|Thomas Edison|Ada Lovelace|Alan Turing|Galileo Galilei|Leonardo da Vinci|William Shakespeare|Jane Austen
Charles Dickens|Mark Twain|Agatha Christie|Ernest Hemingway|George Orwell|Martin Luther King|Abraham Lincoln|George Washington|Winston Churchill|Napoleon Bonaparte|Nelson Mandela|Yuri Gagarin|Amelia Earhart
Henry Ford|Bill Gates|Steve Jobs|Elon Musk|Warren Buffett|Pablo Picasso|Ludwig van Beethoven|Sigmund Freud|Karl Marx|Adam Smith|Louis Pasteur|Alexander Fleming|Alexander Graham Bell|Muhammad Ali|Mohamed Salah|Omar Khayyam
نيل ارمسترونغ|نيل أرمسترونج|إسحاق نيوتن|ماري كوري|وليم شكسبير|نيلسون مانديلا|بيل غيتس|ستيف جوبز|إيلون ماسك|محمد صلاح|محمود درويش|أحمد شوقي|غازي القصيبي|عمر المختار|عمر الخيام|عباس محمود العقاد
سيد درويش|عبد الحليم حافظ|عبدالحليم حافظ|أحمد زويل|زها حديد|جبران خليل جبران|أبو بكر الصديق|عمر بن الخطاب|عثمان بن عفان|علي بن أبي طالب|طارق بن زياد|عمر بن عبدالعزيز|الفول السوداني|فول سوداني
Crystal Palace|Florence Nightingale|Rosa Parks|Sam Altman|Mark Zuckerberg|Satya Nadella|Sundar Pichai|Jeff Bezos|Donald Trump|Barack Obama|Joe Biden|Cristiano Ronaldo|Lionel Messi|Taylor Swift|Dennis Ritchie
Linus Torvalds|Guido van Rossum|Grace Hopper|Stephen Hawking|Michael Jackson|محمد بن سلمان|كريستيانو رونالدو|ليونيل ميسي|تركي آل الشيخ|نزار قباني|أم كلثوم|محمد عبده|ألبرت أينشتاين
Mahatma Gandhi|Leonardo da Vinci|Naguib Mahfouz|Khalil Gibran|Kahlil Gibran|Ibn Battuta|Ibn Khaldun|Omar Khayyam|Agatha Christie""".replace("\n", "|").split("|"))

NOT_NAMES = words("""reems رييس بعدي بعيده العمر المقبل مبلغ بمبلغ قيمه بقيمه بتاريخ بخصوص بشان المقدم المقدمه الاشتراك القسط السنوي الاسبوعي اليومي وجود بوجود روي روى رايت سكوت بقول اذا نسبا رضاعا شيخنا دليل بني لي له لك لنا به بي سعاده رييس رييسه بريدي ايميلي بارك هاني aws i the a an it he she we you they this that my your our his her their is are was am be not no yes ok please thanks thank regards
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
    فضلا ممكن غير لم تم يرجى مطلوب بدون حسب عند بعد قبل خلال اي اكثر اقل جميع كافه نفس مثل كيف متى اين وين ليش ايش وش هل لماذا كم حيث لكن ولكن ايضا فقط
    السبت الاحد الاثنين الثلاثاء الاربعاء الخميس الجمعه الساعه الموعد الاسبوع الشهر السنه المسجل المسجله المذكور المذكوره المدون الحضور الموافق
    management everyone someone anyone nobody people police doctors parents students staff users customers auntie uncle coach captain
    team platform group dept board office desk helpdesk committee council club agency store shop market service services centre center online app
    amazon google microsoft apple netflix uber careem aramco stc mobily zain slack zoom whatsapp telegram facebook instagram twitter linkedin github excel word
    finance legal marketing operations accounting payroll security reception logistics procurement engineering design product quality research
    كذلك وكذلك ايضا ثم قيل يقال يقول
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
    r"عبد ال[ء-ي]+|(?:نور|صلاح|علاء|عز|سيف|شمس|بهاء|بدر|زين|نصر|تاج|حميد|قمر|جلال|برهان|رياض|جمال|حسام|محي|تقي|ضياء|عماد|فخر|كمال|خير|شهاب|ناصر) الدين|(?:رفيق|نور|سيف|شمس|عز|شفيق|نظر|فخر|رشيد) الإسلام|(?:ضيف|غرم|يعن|عطا|جاد|عبيد|شفيع|عطية|هبة) الله|[ء-ي]+"
    r"|\b[Aa]bd(?:[aeu]l)?[ -](?:[AaEe]l[ -]?)?[A-Z][a-z]+|\b(?:[AaEe]l|AL|EL)[ -][A-Z][A-Za-z]+"
    r"|\b(?:O|D)'[A-Z][a-z]+|\b[A-Z][a-z]{1,5}-[a-z]{2,5}\b|[A-Za-zÀ-ÖØ-öø-ɏ]+"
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
    initial: bool = False  # "J." inside or before a name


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
        if entry is None and not arabic and len(raw) > 4 and raw.endswith("s") and key(raw) not in NOT_NAMES and raw[:-1].lower() not in LOWER_WORDS:
            hit = known.get(key(raw[:-1]))  # "ahmeds wedding gift"
            if hit and hit.group in {"woman", "man"} and not hit.everyday:
                entry = hit
        if entry and not arabic and raw.isupper() and text[end : end + 1].isdigit():
            entry = None  # BLAKE3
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


BY_PHONE = re.compile(r"\s?[:(–-]?\s?(?:\+|00|0)[1-9][\d -]{6,}")  # a name with a number right after it
TO_DO = re.compile(r" to (?:send|check|book|call|write|review|update|fix|rotate|chase|prepare|confirm|follow|share|draft|finish|contact|email|schedule|order|bring|test|deploy|talk|ask|buy|get|make|set|clean|print|pay|submit|sign|join|present|handle|collect|speak|arrange|create|move|add|find|look|take|report|reply|meet|help|organi[sz]e|run)\b")
THEIR_NUMBER = re.compile(r"[ ،,:(-]{0,3}(?:رقمه|رقمها|جواله|جوالها|هاتفه|هاتفها|واتسابه)(?![ء-ي])")
WHERE_ARE_YOU = re.compile(r"[ ،,]{1,2}(?:وينك|وينج|فينك|كيفك|كيف حالك|شلونك|شخبارك|وش اخبارك|ردي|رد علي|ردي علي|تعال|تعالي|اتصلي|كلميني|كلمني|جاوبي|لو سمحتي|لو سمحت|ارسلي|ارسل لي|ترى|صباح الخير|مساء الخير|حبيبتي|حبيبي)(?![ء-ي])")
MONTHLY = re.compile(r"(?:السنوي|سعر|[اإ]شتراك|قسط|دخل|راتب|[إا]يجار|تقرير|مبلغ|رسوم|دفع|هدف|اجتماع|فاتور[ةه]|معدل|بدل|سنوي)[ء-ي]*(?: [ء-ي]+){0,3} *$")
KIN = (r"(?:mother|father|mom|mum|dad|parents|husband|wife|son|daughter|brother|sister|kids?|children|family|birthday|wedding|passport|visa|iqama|salary|leave|contract|phone|number|mobile|laptop|email|address|house|flat|car|manager|boss"
       r"|surgery|appointment|results?|cv|resume|shift|desk|application|interview|funeral|condition|medication|dose|baby|teacher|landlord)")
UNLISTED = re.compile(  # places where an English sentence can only hold a person
    r"(?:(?i:\bnext of kin|\bemergency contact|\b(?:book(?:ed|ing)|reserv(?:ed|ation)|register(?:ed)?|table|appointment|policy|account|lease|tickets?) (?:is |are |was |made )?under(?: the name(?: of)?)?|\bin the name of|\bunder the name(?: of)?|\bon behalf of)(?: is|:|,)? ?"
    r"|(?i:\b(?:my|our|his|her|their|your) (?:\w+ )?(?:mother|father|husband|wife|son|daughter|brother|sister|cousin|nephew|niece|uncle|aunt|friend|colleague|neighbou?r|manager|boss|supervisor|assistant|landlord|landlady|roommate|flatmate|tenant|nanny|driver|maid|tutor|teacher|student|client|patient|partner|fianc[eé]e?)),? )(?P<name>[A-Z][a-zà-ÿ]{2,})(?![\w-])"
    rf"|(?<![.!?] )(?<!^)\b(?P<owner>[A-Z][a-zà-ÿ]{{3,}})(?=['’]s (?:\w+ )?{KIN}\b)"
    r"|(?i:\b(?:tenant|landlord|landlady|manager|supervisor|driver|patient|client|customer|colleague|neighbou?r|teacher|doctor|nurse|employee|student|contractor|owner|boss|assistant|agent|guest|candidate|applicant)) \((?P<inside>[A-Z][a-zà-ÿ]{2,})(?= [A-Z][a-zà-ÿ]+\)|\))"
    r"|\b(?P<aged>[A-Z][a-zà-ÿ]{2,})(?=,? \(?(?:aged? \d|\d{1,2}[- ]years?[- ]old|\d{1,2} ?y/?o\b))"
)
INITIAL = re.compile(r"(?<![\w.])[A-Z]\. ?(?=[A-Z][a-z]{2})([A-Z][a-z]+)")


def _labelled(text: str, ws: list[Word], i: int) -> bool:
    """Does this name begin a field or a line, or follow a title?"""
    while i and ws[i].joined:
        i -= 1
    return re.search(r"(?:^|[:\n|])\s*$", text[max(0, ws[i].start - 4) : ws[i].start]) is not None or (i > 0 and ws[i - 1].key in TITLE)


CALLED = words("""اهلي اهل عيالي ربعي اصدقاء اصدقائي صديقات بنات الغالي الغالين سيد استاذي دكتورنا كابتن جماعه شباب اخوان اخوه رب ناس حبيبي حبيبتي حبيب غالي غاليه قلبي عمري روحي هلا ريت سلام ولد بنت دكتور دكتوره استاذ كابتن باشا بيه بيك معلم طويل
    اخي اختي اخوي عزيزي عزيزتي صاحبي صديقي زميلي امي ابوي بابا ماما خال خالي عم عمي جدي جدتي ولدي بنتي ابني حلو حلوه عيني طيب مرحبا ليت ترى زين رجال حرمه مدير باش بشر
    عيال اهل طلاب طالب بنات سيدي سيدتي فندم حاج شيخ امير ملك روبوت ذكاء خوي خويي وجه قوم مسلمين مؤمنين""")


def _called(text: str, w: Word) -> bool:
    """ "When will it arrive, يا X?": whoever is called at the end of a sentence has a name."""
    ends = re.match(r"\s*(?:[؟?!.،,:\n]|$)", text[w.end : w.end + 6]) is not None
    return ends and w.key not in CALLED and _unknown_ok(w)


def _role_two_back(ws: list[Word], i: int) -> bool:
    """ "the delivery driver X": a role, what kind of role, then the name."""
    if i < 2 or not (ws[i].near and ws[i - 1].near and ws[i - 1].text.startswith("ال")) or ws[i - 1].known:
        return False
    role = ws[i - 2].key
    return any(k in ROLE | TITLE or "ال" + k in ROLE | TITLE for k in (role, role[1:])) and role not in {"في", "من", "مع", "عند", "حق", "ابو", "ام"}


NAME_COLUMN = re.compile(r"(?i)^\W*(?:(?:full |first |last |customer |client |patient |employee |student |guest |contact |staff )?name|customer|client|patient|employee|tenant|guest|contact|attendee|driver|student|(?:ال)?اسم.{0,14}|الموظفة?|العميلة?|المريضة?|الطالبة?|الضيف|السائق)\W*$")


def _tables(text: str, ws: list[Word]) -> None:
    """A column headed "name" holds names, in comma lists and in tables drawn with bars."""
    lines, at = [], 0
    for line in text.split("\n"):
        lines.append((at, line))
        at += len(line) + 1
    for n, (_, head) in enumerate(lines[:-1]):
        for bar in ",|;\t،":
            cells = head.split(bar)
            columns = [c for c, cell in enumerate(cells) if NAME_COLUMN.match(cell.strip())] if len(cells) > 1 else []
            if not columns:
                continue
            column: list[list[Word]] = []
            for start, line in lines[n + 1 :]:
                row = line.split(bar)
                if len(row) != len(cells):
                    break
                for c in columns:
                    a = start + len(bar.join(row[:c])) + (c > 0)
                    inside = [w for w in ws if a <= w.start and w.end <= a + len(row[c])]
                    if len(inside) <= 5 and all(w.arabic or w.known or (w.title_case and not w.text.isupper()) for w in inside):
                        column.append(inside)
            if any(w.strong for inside in column for w in inside):  # a column of tools or functions is called "name" too
                for inside in column:
                    for k, w in enumerate(inside):
                        if (w.known or _unknown_ok(w) or (w.arabic and k)) and (w.key not in NOT_NAMES or k):
                            w.name, w.joined = True, k > 0
            break


SPEAKER = re.compile(r"(?m)^[ \t]*(?:\[?[\d/.,: -]{4,22}(?: ?[ap]m| ?[صم])?\]?[ -]*)?(?P<who>[^\W\d_]+(?: [^\W\d_]+){0,2})[ \t]?:(?=\s)")


def _chat(text: str, ws: list[Word], off: list[bool]) -> None:
    """Two or more lines that begin "X: ...", one of them with a sure name: the others are people as well."""
    starts = [w.start for w in ws]
    turns = [list(range(bisect_left(starts, m.start("who")), bisect_left(starts, m.end("who")))) for m in SPEAKER.finditer(text)]
    if len(turns) > 1 and any(turn and ws[turn[0]].name for turn in turns):
        for turn in turns:
            if turn and ws[turn[0]].known and not off[turn[0]] and ws[turn[0]].key not in NOT_NAMES:
                ws[turn[0]].name = True


def _in_an_email(text: str, ws: list[Word]) -> None:
    """ "Abdullahi Warsame | a.warsame.dev@...": a capitalised word that is also in an address nearby is a name."""
    boxes = [m.group(1).lower() for m in re.finditer(r"([A-Za-z0-9_.+-]{4,64})@[A-Za-z0-9-]", text)]
    if boxes:
        for w in ws:
            if not w.arabic and len(w.key) > 3 and w.text[0].isupper() and _unknown_ok(w):
                w.name = w.name or any(w.key in re.sub(r"[^a-z]", " ", box).split() for box in boxes)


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
        if word.startswith("لل") and "ا" + word[1:] in TITLE | ROLE:  # "for the teacher X"
            word = "ا" + word[1:]
        elif word not in TITLE | ROLE and word[:1] in "وفبلك" and word[1:] in TITLE | ROLE:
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
        after = ws[i + 1].key if i + 1 < len(ws) and ws[i + 1].near else ""
        if w.key == key("الشهري") and MONTHLY.search(text[max(0, w.start - 60) : w.start]) and before not in TITLE | ROLE and not (i and w.near and ws[i - 1].known) or w.key == key("مولود") and re.match(r"\s*(?:في|يوم|عام|سنة|بتاريخ|[\d٠-٩])", text[w.end : w.end + 10]) or w.key == key("شيخ") and before == key("يا") and not (i + 1 < len(ws) and ws[i + 1].near and ws[i + 1].known):
            off[i] = True  # "monthly", "born on", "hey man"
        elif (w.key == key("علي") and (before in ON_ME or before[1:] in ON_ME or after in ON_ME_BEFORE)) or re.match(r" *(?:صلى الله|ﷺ|رضي الله|عليه السلام)", text[w.end : w.end + 24]):
            off[i] = True
        elif before == "the" and w.near and w.key in LOWER_WORDS:  # "the Dean of Science"
            off[i] = True
        elif w.known and (w.strong or w.key in seen):
            w.name = True
        elif (w.key in PLACE_BEFORE or w.key in PLACE_AFTER) and before not in TITLE:
            continue
        elif w.known and w.key in NOT_NAMES:
            continue
        elif w.key in TITLE_BEFORE_NAME and i + 1 < len(ws) and ws[i + 1].near and (ws[i + 1].known or ws[i + 1].key in TITLE):
            off[i] = True
        elif w.text in {"Will", "May", "April", "June", "August"} and w.near and (before in GREET or (w.text == "Will" and before in {"with", "and", "for", "from", "by"})):
            w.name = True  # a capital in the middle of a sentence, addressed like a person
        elif not w.known and _first_name_shape(w) and w.title_case and after in {"بن", "بنت", "bin", "bint"} and i + 2 < len(ws) and ws[i + 2].near:
            w.name = True
        elif not w.known and w.arabic and before in ROLE and before not in {"مع", "عند", "حق", "يا", "ابو", "ام", "ابا", "ابي"} and not re.fullmatch("م.{2}و.|.{3,}ي|موجود|جديد|ممتاز|كويس|زين|شاطر|غالي|رخيص|هنا|هذا|اللي", w.key) and THEIR_NUMBER.match(text, w.end) and _unknown_ok(w):
            w.name = True  # "the plumber X, his number is"
        elif w.known and not w.arabic and w.title_case and w.key not in {"hope", "will"} and TO_DO.match(text, w.end) and re.search(r"(?:^|[;:.,•*\n-])\s*$", text[max(0, w.start - 4) : w.start]):
            w.name = True  # "Reem to send the budget; Ben to book a room"
        elif w.known and w.arabic and (WHERE_ARE_YOU.match(text, w.end) and re.search(r"(?:^|[\n:.!؟\"“])\s*$", text[: w.start][-6:]) or before == "لي" and i > 1 and ws[i - 2].key in SAID_AR and text[w.end : w.end + 2].strip().startswith(":")):
            w.name = True  # "X, where are you?", "X told me:"
        elif not w.arabic and not w.known and w.title_case and before in ROLE and w.near and _first_name_shape(w) and re.search(r"(?i)\b(?:my|our|his|her|their|your) (?:\w+ )?$", text[max(0, ws[i - 1].start - 14) : ws[i - 1].start]):
            w.name = True  # "my landlord Giorgos"
        elif w.arabic and re.fullmatch("عبدول|عبدل", w.key) and i + 1 < len(ws) and ws[i + 1].near and ws[i + 1].key not in NOT_NAMES:
            w.name = ws[i + 1].name = ws[i + 1].joined = True  # "عبدول كريم", as Abdul Karim is often written
        elif w.arabic and not w.known and len(w.key) > 5 and w.key.startswith("عبدال"):
            w.name = True  # Servant of the ...: always a name
        elif w.known and w.title_case and BY_PHONE.match(text, w.end):
            w.name = True
        elif w.known and w.arabic and before == "ان" and after in {"ما", "راح", "لن", "لم", "قد", "سوف", "تبي", "يبي", "تقدر", "يقدر"}:
            w.name = True
        elif w.known and w.arabic and (before in CALL_AR or (after in SAID_AR and not w.glued) or _role_two_back(ws, i)):
            w.name = True
        elif w.known and (before in TITLE or before in ROLE):
            w.name = w.title_case or before in TITLE
        elif w.known and not w.arabic and w.title_case and not w.known.group.endswith("family") and i and before and before not in {"in", "of", "the", "on", "at", "this", "last", "next"}:
            w.name = w.key not in NOT_NAMES and not text[max(0, w.start - 8) : w.start].rstrip().endswith((".", "!", "?", ":"))
        elif not w.known and _unknown_ok(w):
            bare_letter = len(before) == 1 and "." not in text[w.start - 2 : w.start]  # "م" alone is not a title, "م." is
            surname = before == key("السيد") and i > 1 and ws[i - 1].near and ws[i - 2].name  # "Adel Mahmoud Al-Sayed, ..."
            if (before in TITLE and not bare_letter and not surname) or (before in OPEN_LATIN and not w.arabic) or w.key in seen:
                w.name = True
            elif not w.arabic and w.text[1:].islower() and ((before in TELL and w.near) or after in SAID or (before == "to" and w.near and any(p.key in HAND for p in ws[max(0, i - 5) : i]))):
                w.name = True
            elif before == key("يا") and w.arabic and _called(text, w):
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
    spots = {m.start(g) for m in UNLISTED.finditer(text) for g in ("name", "owner", "aged", "inside") if m.group(g)}
    for w in ws:
        if w.start in spots and not w.name and (w.known or _unknown_ok(w)) and w.key not in NOT_NAMES:
            w.name = True
    for i, w in enumerate(ws):  # "my son yousif has a fever"
        if i > 1 and w.near and ws[i - 1].near and not w.arabic and not w.title_case and w.known and w.known.group in {"woman", "man"} and len(w.key) > 3 and w.key not in LOWER_WORDS | NOT_NAMES:
            w.name = w.name or (ws[i - 1].key in KINSHIP and ws[i - 2].key in {"my", "our", "his", "her", "their", "your"})
    _chat(text, ws, off)
    if any(w.name for w in ws):
        for i, w in enumerate(ws):  # "رنيم (testing)" in a list of people
            if w.known and w.known.group in {"woman", "man"} and not w.name and not off[i] and w.key not in NOT_NAMES and re.match(r" ?\([^()\n]{1,30}\)", text[w.end : w.end + 34]):
                w.name = re.search(r"(?:[،,:]|\sو|\n[-*•]?)\s*$", text[max(0, w.start - 4) : w.start]) is not None
    for a, link, b in zip(ws, ws[1:], ws[2:], strict=False):  # "أبرار and Khalid"
        if link.key == "and" and link.near and b.near and a.known and not a.name and (b.name or "-" in b.text) and a.title_case and a.key not in NOT_NAMES:
            a.name = a.known.group in {"woman", "man"}
    for a, b in zip(ws, ws[1:], strict=False):  # "Jun-ho Park"
        if "-" in a.text and not a.arabic and not a.known and b.near and b.known and b.title_case and _unknown_ok(a):
            a.name = b.name = b.joined = True
    for m in OWN_SIGN.finditer(text):  # "اخوك X" alone on the last line
        inside = [w for w in ws if m.start("who") <= w.start - w.glued and w.end <= m.end("who")]
        if inside and all(w.key not in NOT_NAMES for w in inside):
            for k, w in enumerate(inside):
                w.name, w.joined = True, k > 0
    _in_an_email(text, ws)
    _tables(text, ws)
    _introductions(text, ws)
    _spread(text, ws, off)
    if _lists(text, ws, off):
        _spread(text, ws, off)
    return _with_initials(text, _parts(ws))


def _with_initials(text: str, parts: list[Part]) -> list[Part]:
    """The letters in "R. K. Venkataraman" and "Eze, Chidi J." belong to the person too."""
    taken: set[int] = set()
    for p in parts:
        if not text[p.start].isascii():
            continue
        spots = []
        if m := re.search(r"(?<![\w.])(?:[A-Z]\. ?){1,3}$", text[max(0, p.start - 10) : p.start]):
            spots.append(max(0, p.start - 10) + m.start())
        if (m := re.match(r" [A-Z]\.(?= ?[A-Z\n,|]|$)", text[p.end : p.end + 5])):
            spots.append(p.end + 1)
        for at in spots:
            for letter in re.finditer(r"[A-Z](?=\.)", text[at : p.start if at < p.start else at + 2]):
                taken.add(at + letter.start())
    return parts + [Part(a, a + 1, None, False, False, False, True) for a in sorted(taken)]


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
    r"(?im)(?:\bmaiden name(?:'s| is|:)(?= [A-Z])|\bmy name(?:'s| is)|\bname\s*:(?!\s*[\w-]+-)|\bnamed|\bsigned by|\bthis is(?= [A-Z])|\bi am(?= [A-Z])|\bi'm(?= [A-Z])|اسمي|الاسم(?: الكامل)?\s*:|^\[?(?:\d{1,4}[/.-]\d{1,2}[/.-]\d{1,4}[,،T ]{1,2})?\d{1,2}:\d{2}(?::\d{2})?(?: ?[ap]m| ?[صم])?\]?(?: ?[-–])? ?(?!(?:error|info|warn\w*|debug|trace|fatal|notice|critical|system|server|client|note|total|status|user|admin|bot|nginx|docker|kernel|redis|postgres|mysql|node|npm|systemd|sshd|cron|app|api|db|web|worker|job|build|test|step)\b)(?=[^\W\d]+(?: [^\W\d]+){0,2}:))\s*"
)
SIGNED = re.compile(r"(?i)(?:regards|sincerely|thanks|thank you|cheers|best|yours|faithfully|تحياتي|التحيه|التحية|شكرا|تقديري|الاحترام|المخلص|المخلصه)(?:[,،.!]?\s*\n+\s*|, (?=[A-Z][a-z]+ [A-Z]))")


SIGNED_BESIDE = re.compile(r"(?:تحياتي|تحياتنا|شكرا|شكرًا|مع التحي[ةه]|مع الشكر|تقديري|المخلص[ةه]?|أخوكم|اخوكم|أختكم|اختكم|محبكم|ابنكم)[ ،,:.-]{1,3}(?:أخوك[م]?|أختك[م]?|اخوك[م]?|اختك[م]?)? ?(?=[ء-ي]+(?: [ء-ي]+){0,2}\s*(?:\n|$))")


_AR_WHO = r"(?:موظف|عميل|مريض|طالب|مستأجر|مستاجر|مستفيد|مستلم|مرسل|سائق|مندوب|محامي|مراجع|متقدم|مرشح|ضيف|راكب|مؤجر|مدير|معلم|كفيل|عامل|والد|ممرض|طبيب|مشترك|مالك|بائع|مشتري|شاهد|متدرب|مشرف)[ةه]?"
LABEL = re.compile(  # the start of a field that holds a person: "Patient: ...", "customer": "..."
    r"(?im)(?:(?<![\w-])(?:full[ _]?name|(?:first|last|sur|family|customer|client|patient|employee|student|guest|contact|user|account|card ?holder)[ _]?name|customer|client|patient|tenant|landlord"
    r"|employee|candidate|applicant|student|teacher|supervisor|driver|nurse|contact(?: person| for [^:\n]{1,30})?|emergency contact(?: for [^:\n]{1,30})?|next of kin|guest|passenger|reviewer|assignee|author|owner|sender|recipient|beneficiary|attendee"
    r"|guests|attendees|participants|members|names|invited|passengers|cv|r[eé]sum[eé]|(?:prepared|approved|reported|submitted|reviewed|written|assigned|requested|signed)[ _](?:by|to)|minutes taken by)"
    rf"|(?:ال)?اسم(?:[ _](?:ال)?(?:{_AR_WHO}|كامل|ثلاثي|رباعي|[أا]ول))?|(?:ال){_AR_WHO}|ولي (?:ال)?[أا]مر(?:ه|ها)?|(?:ال)?وصي|جهة الاتصال|قائمة [ء-ي]{3,12}|الضيوف|المدعو[وي]ن|الأسماء|أسماء [ء-ي]{3,12}|الحضور|الحاضرون|تقييم [أا]داء|السير[ةه] الذاتي[ةه]|سير[ةه] ذاتي[ةه])"
    r"[\"']?\s{0,2}(?:[:=|]|(?<=by)(?= )|[-–] )\s{0,2}[\"'\[]{0,2}\s?"
)


def _introductions(text: str, ws: list[Word]) -> None:
    """After "my name is", in a chat log or under "Regards", take up to four words even if none is on the list."""
    for m in SIGNED_BESIDE.finditer(text):
        for w in ws:
            if m.end() <= w.start - w.glued + 0 <= m.end() + 1 and w.known and w.key not in NOT_NAMES:
                w.name = True
    for pattern, loose in ((INTRODUCED, True), (SIGNED, False), (LABEL, False)):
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
                if not taken and not w.known and (w.arabic and w.text.startswith("ال") and not NISBA.match(w.text) or pattern is LABEL and not re.search("سم|(?i:name)", m.group()) and not _first_name_shape(w)):
                    break
                if pattern is LABEL and taken > 1 and not w.known and w.arabic and not NISBA.match(w.text) and w.key not in JOIN:
                    break
                if len(w.text) == 1 and not w.arabic:  # "I am Thomas K. Whitfield": the K is an initial
                    break
                if w.key in NOT_NAMES or (w.key in ROLE and w.key not in JOIN) or (capital_only and not (w.arabic or w.text.istitle() or w.known)):
                    break
                ends = taken > 1 and "اسمي" in m.group() and re.match(r"\s*(?:[.،,؛\n]|$)", text[w.end : w.end + 3]) and "ال" + w.key not in ROLE | TITLE
                if w.arabic and taken and not w.known and not NISBA.match(w.text) and w.key not in JOIN and ":" not in m.group() and not ends:
                    break
                w.name = True
                w.joined = taken > 0
                taken += 1


OWN_SIGN = re.compile(r"(?m)(?:^|[.،,!] ?)(?:[أا]خوك|[أا]ختك|[أا]خوكم|[أا]ختكم|ابنك|ابنكم|ابنتكم|زميلكم|زميلتكم|جاركم|محبك|محبكم|طالبكم|طالبتكم)[ :،]{1,2}(?P<who>[ء-ي]{3,}(?: [ء-ي]{3,}){0,2})[ .]*\Z")
LIST_LABEL = re.compile(r"(?im)\b(?:attendees|participants|guests|members|passengers|invited|present|absent|names|cc|team)\s?:\s?$")
LIST = re.compile(r"(?<![^\W_])[^\W\d_]{1,30}+(?:[ '’-][^\W\d_]{1,30}+){0,2}(?:\s?[,،]\s?(?:and |و)?[^\W\d_]{1,30}+(?:[ '’-][^\W\d_]{1,30}+){0,2}){2,}")


def _lists(text: str, ws: list[Word], off: list[bool]) -> bool:
    """ "Dilnoza, Marat, Aigerim": in a list of three or more, the names speak for the rest."""
    found = False
    starts = [w.start for w in ws]
    for m in LIST.finditer(text):
        labelled = LIST_LABEL.search(text[max(0, m.start() - 30) : m.start()]) is not None
        items, at = [], m.start()
        for part in re.split(r"[,،]", m.group()):
            items.append(list(range(bisect_left(starts, at), bisect_left(starts, at + len(part)))))
            at += len(part) + 1
        sure = sum(any(ws[i].name for i in item) for item in items)
        if not sure or (sure * 2 < len(items) and not labelled):
            continue
        for item in items:
            if not item or len(item) > 2 or any(ws[i].name or off[i] for i in item):
                continue
            first = ws[item[0]]
            if first.title_case and first.key not in NOT_NAMES and (first.known if first.arabic else first.known or _unknown_ok(first) and first.text[1:].islower()) and (len(item) == 1 or labelled):
                first.name = found = True
    return found


def _spread(text: str, ws: list[Word], off: list[bool]) -> None:
    """Let one sure name vouch for its neighbours."""
    for _ in range(3):
        for i, w in enumerate(ws):
            if not w.name:
                continue
            j = i + 1
            if j < len(ws) and not w.arabic and not ws[j].arabic and not ws[j].name and text[w.end : ws[j].start] == "-" and w.title_case and re.match(r"[A-Z][a-z]", ws[j].text) and ws[j].key not in NOT_NAMES:
                ws[j].name = ws[j].joined = True  # "Osei-Bonsu"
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
                elif same_script and n.arabic and w.joined and n.text.startswith("ال") and len(n.key) > 4 and n.key not in NOT_NAMES | ROLE | TITLE | PLACE_AFTER and not n.text.endswith(("ة", "ه", "ات", "ين", "ون", "ان")):
                    n.name = n.joined = True  # a third word with "Al" after two names is nearly always the family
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
                    if other.known and not other.name and not off[there] and other.title_case and other.key not in NOT_NAMES and re.fullmatch(r"\s*(?:\([^()\n]{1,30}\)\s*)?(?:[،,/&]\s*و?|\sو|\sand\s)\s*(?:(?:أ[مب]و? |ا[مب]و? ))?", gap):
                        other.name = other.arabic == w.arabic or not other.known.everyday or other.known.group in {"woman", "man"}
                    elif not other.known and not other.name and not off[there] and other.arabic == w.arabic and _first_name_shape(other) and re.fullmatch(r"\s*[،,]\s*", gap):
                        # one unlisted word alone between two commas, beside a name
                        left, right = text[max(0, other.start - other.glued - 3) : other.start - other.glued].rstrip(" "), text[other.end : other.end + 3].lstrip(" ")
                        far = there + 1 if there > i else there - 1
                        between = left.endswith((",", "،", ":")) and right.startswith((",", "،", ".", "\n"))
                        other.name = between and (left.endswith(":") or (0 <= far < len(ws) and ws[far].name))
        sure = {w.key for w in ws if w.name and w.key not in JOIN}
        families = {w.key for w in ws if w.name and w.joined and not w.known}
        for a, b in zip(ws, ws[1:], strict=False):  # "Rosalind Achterberg", when Freya Achterberg is in the same text
            if b.key in families and b.near and a.arabic == b.arabic and not a.name and not a.known and _first_name_shape(a):
                a.name = b.name = b.joined = True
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
            woman = woman and not (w.joined and ws[i - 1].key == "بنت")  # after "daughter of" comes the father
            last = not (i + 1 < len(ws) and ws[i + 1].name and ws[i + 1].joined)
            titled = i > 0 and ws[i - 1].key in {"mr", "mrs", "ms", "dr", "prof"}
            family = bool(NISBA.match(w.text) or re.match(r"[AaEe]l[- ]", w.text)) or (last and (w.joined or titled))
        parts.append(Part(w.start, w.end, w.known, family, woman, not w.joined))
    return parts
