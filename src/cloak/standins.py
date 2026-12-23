"""The people and codes the chatbot sees instead."""
from __future__ import annotations

# (Arabic, Latin). First names are common ones; family names are made from plants, so the whole person is clearly
# invented. Left out because they are everyday words: "coral", "narcissus", "turquoise".
WOMEN = [
    ("لجين", "Lujain"), ("رزان", "Razan"), ("رهف", "Rahaf"), ("تالين", "Taleen"), ("شادن", "Shaden"), ("سديم", "Sadeem"),
    ("هديل", "Hadeel"), ("أسيل", "Aseel"), ("رغد", "Raghad"), ("رتيل", "Rateel"), ("ميسم", "Maysam"), ("نوير", "Nuwair"),
]
MEN = [
    ("فراس", "Firas"), ("مازن", "Mazen"), ("هيثم", "Haitham"), ("قصي", "Qusai"), ("مهند", "Muhannad"), ("زياد", "Ziyad"),
    ("لؤي", "Luay"), ("أنس", "Anas"), ("باسل", "Basil"), ("غسان", "Ghassan"), ("مروان", "Marwan"), ("طلال", "Talal"),
    ("بشار", "Bashar"), ("تميم", "Tamim"), ("عاصم", "Asim"), ("رامز", "Ramez"),
    ("أيهم", "Ayham"), ("نزار", "Nizar"), ("ليث", "Laith"), ("كنان", "Kinan"), ("أوس", "Aws"), ("وضاح", "Waddah"), ("لقمان", "Luqman"),
    ("مؤيد", "Moayad"), ("صهيب", "Suhaib"), ("قتيبة", "Qutaiba"), ("عمار", "Ammar"), ("عدنان", "Adnan"), ("بسام", "Bassam"), ("جواد", "Jawad"),
]
FAMILIES = [
    ("الياسميني", "Al-Yasmini"), ("الزعفراني", "Al-Zafarani"), ("السوسني", "Al-Sawsani"),
    ("العنبري", "Al-Anbari"), ("الريحاني", "Al-Rihani"), ("الخزامي", "Al-Khuzami"), ("الكهرماني", "Al-Kahramani"),
    ("البيلساني", "Al-Bailasani"), ("الصنوبري", "Al-Sanawbari"), ("الأقحواني", "Al-Uqhuwani"),
    ("الكافوري", "Al-Kafouri"), ("السندياني", "Al-Sindiyani"), ("العقيقي", "Al-Aqiqi"), ("العوسجي", "Al-Awsaji"), ("الغاردينياني", "Al-Gardiniani"),
    ("اللوتسي", "Al-Lotusi"), ("الدفلاوي", "Al-Diflawi"), ("الصفصافي", "Al-Safsafi"),
]
# Names used for women and men alike, because the list does not say which a Western name is.
WESTERN_FIRST = [
    ("أفيري", "Avery"), ("كوين", "Quinn"), ("مارلو", "Marlowe"), ("إليري", "Ellery"), ("لينوكس", "Lennox"), ("هوليس", "Hollis"),
    ("إيمرسون", "Emerson"), ("ساتون", "Sutton"), ("تاتوم", "Tatum"), ("ويندل", "Wendell"),
]
WESTERN_FAMILY = [
    ("آشكومب", "Ashcombe"), ("ثيسلوود", "Thistlewood"), ("ميريويذر", "Merriweather"), ("بينيفيذر", "Pennyfeather"),
    ("هولينغسورث", "Hollingsworth"), ("فيربروك", "Fairbrook"), ("لارخهيرست", "Larkhurst"), ("وينترسبي", "Wintersby"),
    ("هيذركوت", "Heathcote"), ("برامبلي", "Brambley"),
]
POOLS = {"woman": WOMEN, "man": MEN, "family": FAMILIES, "western-first": WESTERN_FIRST, "western-family": WESTERN_FAMILY}

# How a code looks when it leaves. Every code carries its own number, so a mangled one can still be recognised.
# The X's make sure that no stand-in is ever somebody's real number.
SHAPES = {
    "phone": "05XXXX{n}", "national_id": "{lead}XXXX{n}", "iban": "SAXXXX{n}", "card": "4XXXX{n}", "email": "mailXXXX{n}@example.com",
    "address-ar": "شارع XXXX{n}", "address-en": "XXXX{n} Street", "secret": "KEYXXXX{n}", "username": "userXXXX{n}", "ip": "IPXXXX{n}", "host": "HOSTXXXX{n}", "birthdate": "DATEXXXX{n}", "plate": "PLATEXXXX{n}", "person": "XXXX{n}",
    "other": "XXXX{n}",
}
