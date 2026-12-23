"""Everything here is invented."""
import json
import pathlib
import time

import pytest
from score import fixed_wall

from cloak import Wall
from cloak.detect import find

ROOT = pathlib.Path(__file__).parent.parent
ID, IBAN = "1000022010", "SA5280000000129944532028"


def sent(text: str) -> str:
    return Wall().hide(text).text


@pytest.mark.parametrize(("text", "expected"), [
    ("أرسلت الملف لسارة ولخالد", "أرسلت الملف للجين ولفراس"),
    ("للقحطاني حق", "للياسميني حق"),
    ("Hi Sarah, call سارة", "Hi Lujain, call لجين"),
    ("جوالي ٠٥٥ ١٢٣ ٤٥٦٧ أو +966551234567", "جوالي 05XXXX101 أو +9665XXXX101"),
    (f"رقم الهوية {ID}", "رقم الهوية 1XXXX101"),
    (f"iban {IBAN.lower()}", "iban SAXXXX101"),
    ("أسكن في حي النرجس، شارع الندى 12، الرياض", "أسكن في شارع XXXX101، الرياض"),
    ("at 14 Palm Street, Flat 3, Jeddah", "at XXXX101 Street, Jeddah"),
    ("wifi password is Falcon#77", "wifi password is KEYXXXX101"),
    ("mail reem@clinic.sa", "mail mailXXXX101@example.com"),
    ("postgres://admin:S3cr3t!pw@db:5432", "postgres://admin:KEYXXXX101@db:5432"),
    ("حوّل لـYousef على", "حوّل لـFiras على"),
    ("أرسل لـtalent@nimbus-labs.sa", "أرسل لـmailXXXX101@example.com"),
    ("my landlord mr. khan", "my landlord mr. Ashcombe"),
    ("الرمز OTP ما يوصل على 0522 222 111", "الرمز OTP ما يوصل على 05XXXX101"),
    ("رقمي السري للبطاقة 7731 لا تنساه", "رقمي السري للبطاقة KEYXXXX101 لا تنساه"),
    ("رقم البوابة السري 9021", "رقم البوابة السري KEYXXXX101"),
    ("حسابي في البنك رقمه 10200000456789", "حسابي في البنك رقمه SAXXXX101"),
    ("my ssn is 078-05-1120", "my ssn is 0XXXX101"),
    ("plate 34 ABC 123", "plate PLATEXXXX101"),
    ("with secret h8Gk2pQz9Lm4Tn7Vb1Xc6Rf3Ws0Yd5Ju+Ae/Io2 was pushed", "with secret KEYXXXX101 was pushed"),
    ("export STRIPE_WEBHOOK=whsec_7Jd2kQp9Xv4mTn8RbL1sWc6Z", "export STRIPE_WEBHOOK=KEYXXXX101"),
    ("newthing_live_9sKq2VbT7xWm4RzL8pYc", "KEYXXXX101"),
    ("bot 8123456789:AAH4kQz9rTmV2xLp7NcW5bYd3Gs1Jf6Ue0o", "bot KEYXXXX101"),
    ("send the wifi pass\n09:15 Reem: its bluepanda_93!x", "send the wifi pass\n09:15 Lujain: its KEYXXXX101"),
    ("كم الرمز؟\n9921 حق الباب", "كم الرمز؟\nKEYXXXX101 حق الباب"),
    ("backup codes: 4f9k-2lmz, 7xrt-4wv8", "backup codes: KEYXXXX101, KEYXXXX102"),
    ("seed phrase: " + " ".join(["apple", "river", "tiger"] * 4), "seed phrase: KEYXXXX101"),
    ("The car on the parking permit is ABJ 3320.", "The car on the parking permit is PLATEXXXX101."),
    ("المركبة ذات اللوحة 5093 ط ن ج", "المركبة ذات اللوحة PLATEXXXX101"),
    ("my car KSA 4821 XRB", "my car PLATEXXXX101"),
    ("السباك أبانوس رقمه 0599990000", "السباك فراس رقمه 05XXXX101"),
    ("شهد وينك؟", "لجين وينك؟"),
    ("نسيت رمز الخزنة؟ لا، لقيته: ٨٨٢٠٤١.", "نسيت رمز الخزنة؟ لا، لقيته: KEYXXXX101."),
    ("Backup account uses Zq7-hT2m-Kp9x-Lw4c.", "Backup account uses KEYXXXX101."),
    ("تاريخ ولادتها الخامس من شعبان ١٤٢٠هـ، كم عمرها", "تاريخ ولادتها DATEXXXX101، كم عمرها"),
    ("born on the fifth of May 1990", "born on DATEXXXX101"),
    ("Reem to send the budget", "Lujain to send the budget"),
    ("اتصل على عمتك هدى", "اتصل على عمتك لجين"),
    ('the passphrase is "copper kettle 9 moons"', 'the passphrase is "KEYXXXX101"'),
    ("https://api.test/v1?key=ab12CD34ef56GH78", "https://api.test/v1?key=KEYXXXX101"),
    ("رقمي صفر خمسة خمسة ستة ثلاثة ثلاثة اثنين واحد صفر تسعة", "رقمي 05XXXX101"),
    ("username: r.delacroix", "username: userXXXX101"),
    ("My landlord Giorgos is late", "My landlord Avery is late"),
    ("قائمة الضيوف: بدرية، نوال، أم سعد", "قائمة الضيوف: لجين، رزان، أم فراس"),
    ("رمز الخزنة 664021", "رمز الخزنة KEYXXXX101"),
    ("رمز الدخول صار 1953 من اليوم", "رمز الدخول صار KEYXXXX101 من اليوم"),
    ("the safe is 48-17-93", "the safe is KEYXXXX101"),
    ("Next of kin 07700 900123.", "Next of kin 05XXXX101."),
    ("ring (020) 7946 0958 ext. 4412", "ring 05XXXX101"),
    ("أنا من مواليد 14 مارس 1998 في أبها", "أنا من مواليد DATEXXXX101 في أبها"),
    ("DOB: 1424-02-29", "DOB: DATEXXXX101"),
    ("my son was born on the 2nd of August 2017", "my son was born on DATEXXXX101"),
    ("لوحتها ح د ر 4821", "لوحتها PLATEXXXX101"),
    ("a car, LM68 XKP, outside", "a car, PLATEXXXX101, outside"),
    ("the flat is 112 al nakheel st, Jeddah", "the flat is XXXX101 Street, Jeddah"),
    ("في مجمع الندى السكني، مبنى C، شقة 204", "في شارع XXXX101"),
    ("CV: Zorvandi Quellmar | z.quellmar.dev@mail.com", "CV: Avery Ashcombe | mailXXXX101@example.com"),
    ("متى توصل الشحنة يا ذيبانة؟", "متى توصل الشحنة يا فراس؟"),
    ("name,team\nSarah Orvellin,QA\nZorvandi Quell,Ops", "name,team\nLujain Ashcombe,QA\nAvery Thistlewood,Ops"),
    ("Signed, Thomas K. Whitfield", "Signed, Avery X. Ashcombe"),
    ("The passphrase: correct horse battery staple", "The passphrase: KEYXXXX101"),
    ("Username is lwilson, pw is Marble-Tuesday-9", "Username is userXXXX101, pw is KEYXXXX102"),
    ("موقعي: https://maps.app.goo.gl/kF9sT2xLm1", "موقعي: XXXX101 Street"),
    ("notified it.hamad about it", "notified userXXXX101 about it"),
    ("العنوان الوطني: 3344 الأمير سلطان", "العنوان الوطني: شارع XXXX101"),
    ("the server is at 192.168.1.20", "the server is at IPXXXX101"),
    ("الايبي حقه ١٠٫٢٠٫٣٠٫٤٠", "الايبي حقه IPXXXX101"),
    ("IPv6: 2001:db8:85a3::8a2e:370:7334", "IPv6: IPXXXX101"),
    ("Computer name: MUNA-WORKPC", "Computer name: HOSTXXXX101"),
    ("ping nas.home.arpa and DESKTOP-4KX9QTB", "ping HOSTXXXX101 and HOSTXXXX102"),
    ("ssh hamad@45.77.120.9", "ssh userXXXX101@IPXXXX102"),
    ("سنابي sara_x99", "سنابي userXXXX101"),
    ("Authorization: Basic bm91cmE6cGFzczEyMzQ=", "Authorization: Basic KEYXXXX101"),
    ('wifi_pass = "najd-Kite-4482"', 'wifi_pass = "KEYXXXX101"'),
    ("DOB 1991/3/7, height 170", "DOB DATEXXXX101, height 170"),
    ("Next of kin, Dilnoza, is on her way", "Next of kin, Avery, is on her way"),
    ("The tenant (Yerlan Seitkali) has not paid", "The tenant (Avery Ashcombe) has not paid"),
    ("Attendees: Dilnoza, Marat, Sarah", "Attendees: Avery, Quinn, Lujain"),
    ("its for ahmeds wedding", "its for Firas wedding"),
    ("patient Kwabena Osei-Bonsu", "patient Avery Ashcombe-Thistlewood"),
    ("أبغى إجازة بكره\nأخوك دعيج", "أبغى إجازة بكره\nأخوك فراس"),
    ("الطالبة رغد عبدالله المشيقح", "الطالبة لجين فراس الياسميني"),
    ("22/4 Lakshmi Nagar, Kochi", "XXXX101 Street, Kochi"),
    ("بيتي في الملقا، فيلا رقم 88", "بيتي في شارع XXXX101"),
    (r"C:\Users\noura.s\cv.docx", r"C:\Users\userXXXX101\cv.docx"),
])
def test_hides(text, expected):
    assert sent(text) == expected


@pytest.mark.parametrize("text", [
    "والوضع كريم وجميل، أمل أن يستمر", "وسارت الأمور لدينا بشكل حسن", "جامعة الملك سعود وجامعة الملك فيصل", "محمد صلى الله عليه وسلم",
    "رقم طلبي 1000017672 لم يصل", "Order 4000-7781-2290 shipped", "API_KEY=<your-key-here> and process.env.API_KEY", "Alan Turing wrote this in 1950",
    "version 4.12.1, call 920012345", "In May the rose garden was green", "King Fahd University of Petroleum", "commit 9f8c2ab41d", "The password policy changed in 2026.",
    "إيميلي هو الأفضل للتواصل", 'He sent a "password reset" email and "try again" message', "https://shop.test/item?code=SUMMER2026&color=red", "user: postgres", "Hope to meet you soon", "Pick good user names. You can change them", "راتبي 9000 والقسط الشهري 800", "يا شيخ وش السالفة", "الاشتراك السنوي أرخص من الشهري", "use XXX 0000 as a car plate placeholder", "يسكن الناس قرب الأنهار", "What did Neil Armstrong say?", "أحفظه بطريقة آمنة", "حساسية من الفول السوداني", "max_tokens=4096", "وش الرمز البريدي؟\n12345 حق الرياض",
    "I bought a car, model GLE 450, for SAR 210000 in MAR 2024", "order ABC 1234 for car mats", "primary key user_accounts_2024_idx_main", "09:15:23 nginx: restarted", "What is the password policy?\nIt changed in 2026", "The Dean of Science will speak", "راحت فلوسي كلها", "طلعت النتيجة اليوم", "Order account number 12", "ما علي دين لأحد", "أنا محتاج مساعدة في الواجب", "الموعد يوم الأحد الساعة 5", "Our toll-free line is 800 123 4567",
    "Meeting on 14 March 2026 at 5", "عيد الفطر 1 شوال 1447", "2 people on the road", "name,size\nDEBUG,3\nVite,4", "رمز المنتج 48213", "رمز الخصم SAVE2026", "أ ب ج",
    "listen on 127.0.0.1, mask 255.255.255.0, dns 8.8.8.8", "version 3.12.4.1 is out", "الاصدار 3.12.4.1 من البرنامج", "React-18, node-20 and web-app-2 on Windows 10.0.19045", r"the range \x00-\x7F]", "the host is gone", "GitHub: issues, pull requests", "run as code", "BLAKE3 is fast", "Riyadh, Jeddah, Dammam", "from @media and @property", "قرأت العمر والمبلغ في الجدول",
])
def test_leaves_alone(text):
    assert sent(text) == text


# (what the chatbot wrote, what the person should read), against the table in bench/score.py
BENT = [
    ("Dear LUJAIN AL-YASMINI,", "Dear SARAH AL-QAHTANI,"), ("lujain's file", "sarah's file"), ("Lojayn Alyasmini", "Sarah Al-Qahtani"), ("Ms. Yasmini", "Ms. Qahtani"),
    ("**Lujain** and _Firas_", "**Sarah** and _Khalid_"), ("وللجين وفراس", "ولسارة وخالد"), ("رأيتُ فراسًا ولجينَ", "رأيتُ خالدًا وسارةَ"), ("إلى فراسٍ", "إلى خالدٍ"),
    ("للياسميني", "للقحطاني"), ("والياسميني", "والقحطاني"), ("آل ياسميني", "آل قحطاني"), ("لُجَين", "سارة"), ("Al Yasmini, Lujain", "Al-Qahtani, Sarah"),
    ("05 XXXX 101", "0551234567"), ("05XX-XX-101", "0551234567"), ("+966 5XXXX101", "+966551234567"), ("٠٥XXXX١٠١", "0551234567"), ("SA XXXX 103", IBAN),
    ("saxxxx103", IBAN), ("key-xxxx-107", "sk-test-9fK2mQ7xLw4ZrT8vBn3C"), ("[x](mailto:mailXXXX104@example.com)", "[x](mailto:sarah.q@noorclinic.sa)"),
    ("بشارع XXXX 105", "بحي النرجس، شارع الندى 12"), ("at xxxx106 street, Riyadh", "at 14 Palm Street, Flat 3, Riyadh"), ("the Ashcombes", "the Carters"),
    ("لـLujain", "لـSarah"), ("tell Firās", "tell Khalid"), ("engineer F. Al-Yasmini", "engineer K. Al-Qahtani"), ("**شارع** **XXXX105**", "**حي النرجس، شارع الندى 12**"),
    ("Dear Mr. al-Yasmini", "Dear Mr. al-Qahtani"), ("born DATE XXXX 108.", "born 14/03/1998."), ("(datexxxx108)", "(14/03/1998)"), ("plate-xxxx-109", "ح د ر 4821"),
    ("لوحة PLATEXXXX١٠٩", "لوحة ح د ر 4821"), ("لمازنٍ", "لعمر"), ("lujain.alyasmini", "sarah.alqahtani"), ("| lujain alyasmini |", "| sarah al-qahtani |"), ("Firass is here", "Khalid is here"),
    ("الشعاب المرجانية جميلة", "الشعاب المرجانية جميلة"), ("Street XXXX105", "حي النرجس، شارع الندى 12"), ("XXXX105 شارع", "حي النرجس، شارع الندى 12"), ("إلى الشارع XXXX105", "إلى حي النرجس، شارع الندى 12"),
    ("XXXX106 Str.", "14 Palm Street, Flat 3"), ("SA**XXXX103**", f"**{IBAN}**"), ("05****101", "0551234567"), ("أهلا لجينة", "أهلا سارة"), ("رووينا آشكومب", "إيميلي كارتر"), ("two * three * 101", "two * three * 101"), ("الياسمينيين", "القحطانيين"), ("عزيزتي روينا آشكوم", "عزيزتي إيميلي كارتر"),
    ("Error code XXX101", "Error code XXX101"), ("Rowan trees", "Rowan trees"), ("بفراسة عالية", "بفراسة عالية"), ("Section 101", "Section 101"), ("Fires are out", "Fires are out"), ("لجنة الفرسان", "لجنة الفرسان"),
]


@pytest.mark.parametrize(("answer", "expected"), BENT)
def test_restores_bent_stand_ins(answer, expected):
    assert fixed_wall().restore(answer).text == expected


def test_same_person_same_stand_in_for_the_whole_conversation():
    wall = Wall()
    first = wall.hide("كلمت سارة القحطاني").text
    second = wall.hide("Tell Sarah Al Qahtani").text
    assert first == "كلمت لجين الياسميني" and second == "Tell Lujain Al-Yasmini"
    assert wall.restore("Dear Lujain, لجين").text == "Dear Sarah, سارة"


def test_a_name_never_typed_in_that_script_is_marked_as_a_guess():
    wall = Wall()
    wall.hide("كلمت سارة القحطاني")
    back = wall.restore("Dear Lujain Al-Yasmini")
    assert back.text == "Dear Sarah Al-Qahtani" and all(p.guess for p in back.pieces if p.kind)


def test_once_hidden_hidden_everywhere():
    wall = Wall()
    wall.hide("the door code is 48213")
    assert "48213" not in wall.hide("so 48213 does not open it").text


def test_a_stand_in_is_never_a_name_already_in_the_text():
    text = "Lujain met Sarah"
    wall = Wall()
    out = wall.hide(text)
    assert "Lujain" not in out.text and wall.restore(out.text).text == text


def test_corrections_by_hand():
    wall = Wall()
    wall.hide_also("Project Falcon")
    assert "Falcon" not in wall.hide("about project falcon").text
    wall.leave("Sarah")
    assert wall.hide("Hi Sarah").text == "Hi Sarah"


def test_more_people_than_invented_names():
    names = ["Rajesh", "Priya", "Emma", "Oliver", "Lucas", "Ethan", "Liam", "Noah", "Carlos", "Pedro", "Marco", "Luca", "Hans", "Pierre", "Anna"]
    text = ", ".join(names)
    wall = Wall()
    out = wall.hide(text).text
    assert not any(n in out for n in names) and wall.restore(out).text == text


def test_initials_come_back_only_beside_their_name():
    wall = Wall()
    text = "Minutes by R. K. Venkataraman and Abdullah M. Al-Harbi"
    out = wall.hide(text).text
    assert "R." not in out and "M." not in out and wall.restore(out).text == text
    assert wall.restore("Vitamin X. is fine").text == "Vitamin X. is fine"


def test_unrestored_codes_are_reported():
    assert fixed_wall().restore("Send it to 05XXXX999").leftovers


def test_nothing_hidden_is_still_in_what_leaves():
    for line in (ROOT / "bench/practice/detect.jsonl").read_text("utf-8").splitlines():
        text = json.loads(line)["text"]
        wall = Wall()
        out = wall.hide(text).text
        assert not [f for f in find(text) if f.part is None and len(f.value) > 5 and f.value in out]
        assert wall.restore(out).text == text


@pytest.mark.parametrize("text", ["", " ", "\n", "x", "XXXX", "🙂 سارة 🙂", "\u200fسارة\u200f 05\u200c51234567", "a" * 5000])
def test_odd_input_survives(text):
    wall = Wall()
    assert wall.restore(wall.hide(text).text).text == text


def test_two_numbers_in_words_stay_two():
    wall = Wall()
    text = "zero five five one two three four five six seven, or: one two three four five six seven eight"
    out = wall.hide(text).text
    assert out == "05XXXX101, or: 05XXXX102" and wall.restore(out).text == text


def test_computers_round_trip():
    text = "ssh hamad@45.77.120.9, then \\\\nas-home\\media and DESKTOP-4KX9QTB"
    wall = Wall()
    out = wall.hide(text).text
    assert not any(x in out for x in ("hamad", "45.77", "nas-home", "4KX9QTB")) and wall.restore(out).text == text


@pytest.mark.parametrize("text", ["a" * 30000, "XX" * 15000, "AB-" * 10000, "Aa, " * 8000, "Aa: b\n" * 5000, "server is " * 3000, "10." * 10000], ids=str.__len__)
def test_hostile_text_is_not_slow(text):
    start = time.perf_counter()
    Wall().hide(text)
    assert time.perf_counter() - start < 6


def test_every_listed_name_has_a_group():
    from cloak.names import lexicon

    assert {k.group for k in lexicon().values()} == {"woman", "man", "family", "western-first", "western-family"}
