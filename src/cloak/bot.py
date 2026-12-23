"""A practice chatbot, so the page can be tried with no account and no network.

It is a small script, not an AI. It is given only the text that would leave the PC and never the wall, so everything it says
is written with stand-ins. It also bends them a little on purpose, because real chatbots do.
"""
from __future__ import annotations

import re

from .standins import POOLS
from .text import is_arabic

CODE = re.compile(r"(?:\+9665|05|[A-Z\d]|SA|KEY|DATE|PLATE|HOST|IP|mail|user|شارع )?XXXX\d{3}(?:@example\.com| Street)?")


def people(text: str) -> list[tuple[str, str]]:
    """The invented people in the text, as (Arabic, English), first and family names put together."""
    spots: list[tuple[int, int, str, str]] = []
    for group, pool in POOLS.items():
        for arabic, latin in pool:
            forms = [arabic, "ل" + arabic[2:]] if arabic.startswith("ال") else [arabic]
            for form in [*forms, latin]:
                for m in re.finditer(rf"{re.escape(form)}(?![^\W_])", text):
                    spots.append((m.start(), m.end(), arabic, latin))
        del group
    spots.sort()
    found: list[tuple[str, str]] = []
    end = -9
    for a, b, arabic, latin in spots:
        if a < end:
            continue
        if found and re.fullmatch(r" (?:[A-Z]\. )?", text[end:a]):
            found[-1] = (f"{found[-1][0]} {arabic}", f"{found[-1][1]} {latin}")
        else:
            found.append((arabic, latin))
        end = b
    unique: list[tuple[str, str]] = []
    for person in found:
        if not any(person[0].split()[0] == other[0].split()[0] for other in unique):
            unique.append(person)
    return unique


def _sender_first(text: str) -> list[tuple[str, str]]:
    """A reply goes to whoever wrote the message: the one after "I am", or the name it is signed with."""
    who = people(text)
    m = re.search(r"(?:\bأنا|انا|اسمي|My name is|I am|I'm)\s+(\S+)", text)
    last = text.strip().split("\n")[-1].strip()
    for hint in ([m.group(1)] if m else []) + ([last] if len(last) < 40 else []):
        for i, (arabic, latin) in enumerate(who):
            if arabic.split()[0] in hint or latin.split()[0] in hint:
                return [who[i], *who[:i], *who[i + 1 :]]
    return who


def codes(text: str) -> dict[str, str]:
    kinds = {"phone": r"^(?:\+9665|05)", "iban": "^SA", "email": "^mail", "secret": "^KEY", "address": "شارع|Street", "birth": "^DATE", "plate": "^PLATE", "ip": "^IP", "host": "^HOST", "user": "^user", "id": r"^[A-Z\d]XXXX"}
    found: dict[str, str] = {}
    for m in CODE.finditer(text):
        kind = next((k for k, p in kinds.items() if re.search(p, m.group())), "other")
        found.setdefault(kind, m.group())
    return found


def _spaced(code: str) -> str:
    return re.sub(r"(X{4})(\d{3})", r" \1 \2", code)


def answer(sent: str, task: str) -> str:
    arabic = is_arabic(sent)
    if task == "translate":
        return _card(sent, not arabic)
    if task == "summary":
        return _summary(sent, arabic)
    return _reply(sent, arabic)


def _reply(sent: str, arabic: bool) -> str:
    who, c = _sender_first(sent), codes(sent)
    lines: list[str] = []
    if arabic:
        lines.append(f"أهلًا {who[0][0]}،" if who else "أهلًا بك،")
        lines.append("شكرًا على رسالتك، وصلتنا التفاصيل كاملة.")
        if "phone" in c:
            lines.append(f"سنتصل بك على{_spaced(c['phone']) if c['phone'][0] == '+' else ' ' + _spaced(c['phone'])} خلال يومين.")
        if "id" in c:
            lines.append(f"سجّلنا الطلب برقم الهوية {c['id'].lower()}.")
        if "iban" in c:
            lines.append(f"سيصل المبلغ إلى الحساب {_spaced(c['iban'])}.")
        if "address" in c and "شارع" in c["address"]:
            lines.append(f"وسيمر المندوب بـ{c['address']}.")
        if "email" in c:
            lines.append(f"أرسلنا نسخة إلى {c['email'].capitalize()}.")
        if "secret" in c:
            lines.append(f"نصيحة: غيّر {c['secret'].lower()} لأنك كتبته في رسالة.")
        if len(who) > 1:
            lines.append(f"وبلّغنا تحياتك لـ{who[1][0]}.")
        return lines[0] + "\n\n" + "\n".join(lines[1:]) + "\n\nمع التحية"
    lines.append(f"Dear {who[0][1]}," if who else "Hello,")
    lines.append("Thank you for your message. We have everything we need.")
    if "phone" in c:
        lines.append(f"We will call you on {_spaced(c['phone'])} within two days.")
    if "id" in c:
        lines.append(f"Your request is filed under ID {c['id'].lower()}.")
    if "iban" in c:
        lines.append(f"The amount will go to {_spaced(c['iban'])}.")
    if "address" in c:
        lines.append(f"The courier will come to {c['address'].lower()}.")
    if "email" in c:
        lines.append(f"A copy is on its way to {c['email'].capitalize()}.")
    if "secret" in c:
        lines.append(f"One tip: change {c['secret'].lower()}, because you typed it into a message.")
    if len(who) > 1:
        lines.append(f"We have also told {who[1][1].split()[0].upper()}'s team.")
    return lines[0] + "\n\n" + "\n".join(lines[1:]) + "\n\nKind regards"


def _facts(sent: str, arabic: bool) -> list[tuple[str, str]]:
    who, c = people(sent), codes(sent)
    names = "، ".join(p[0] for p in who) if arabic else ", ".join(p[1] for p in who)
    labels = [("الأشخاص", "People", names)] if who else []
    for kind, ar, en in (("phone", "الجوال", "Phone"), ("email", "البريد", "Email"), ("id", "رقم الهوية", "ID"), ("birth", "تاريخ الميلاد", "Date of birth"), ("plate", "لوحة السيارة", "Car plate"), ("iban", "الآيبان", "IBAN"), ("address", "العنوان", "Address"), ("host", "الجهاز", "Computer"), ("ip", "عنوان الشبكة", "Network address"), ("user", "اسم المستخدم", "User name"), ("secret", "كلمة سر", "Secret")):
        if kind in c:
            labels.append((ar, en, _spaced(c[kind]).strip() if kind in ("phone", "iban") else c[kind]))
    return [(ar if arabic else en, value) for ar, en, value in labels]


def _summary(sent: str, arabic: bool) -> str:
    facts = _facts(sent, arabic)
    if not facts:
        return "لم أجد أسماء أو أرقامًا في الرسالة." if arabic else "I found no names or numbers in the message."
    who = people(sent)
    first = who[0] if who else None
    if arabic:
        head = f"الرسالة تخص {first[0]}، وهذه أهم التفاصيل:" if first else "أهم التفاصيل:"
    else:
        head = f"This message is about {first[1]}. The main details:" if first else "The main details:"
    return head + "\n\n" + "\n".join(f"- {k}: {v}" for k, v in facts)


def _card(sent: str, arabic: bool) -> str:
    """ "Translation": the same facts in the other language, with the names in the other script."""
    who = people(sent)
    if arabic:
        head = f"إلى {who[0][0]}،\n\nهذه بيانات الرسالة بالعربية:" if who else "بيانات الرسالة بالعربية:"
    else:
        head = f"To {who[0][1]},\n\nHere are the details of the message in English:" if who else "The details of the message in English:"
    return head + "\n\n" + "\n".join(f"- {k}: {v}" for k, v in _facts(sent, arabic))
