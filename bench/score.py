"""Score the engine. Usage: python bench/score.py [practice|practice2|heldout|heldout2|...|heldout7] [--show] [--json]

--show prints the misses. Never use it on a sealed set before the engine is frozen.
"""
import collections
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "src"))
from cloak import Wall  # noqa: E402
from cloak.detect import find  # noqa: E402
from cloak.names import find_doubtful, lexicon  # noqa: E402
from cloak.text import key  # noqa: E402

TAG = re.compile(r"</?([a-z_]+)>")
TITLES = {key(w) for w in "Mr Mrs Ms Miss Dr Prof Eng د م أ السيد السيدة الدكتور الدكتورة الأستاذ الأستاذة المهندس الشيخ أبو أم بن بنت آل bin bint al el de la dela del ولد ديلا دي".split()}


def strip_tags(marked: str) -> tuple[str, list[tuple[str, int, int]]]:
    text, gold, last, start = "", [], 0, 0
    for m in TAG.finditer(marked):
        if m.group(1) not in KINDS:
            continue
        text += marked[last : m.start()]
        if m.group().startswith("</"):
            gold.append((m.group(1), start, len(text)))
        start, last = len(text), m.end()
    return text + marked[last:], gold


KINDS = ["person", "phone", "national_id", "iban", "card", "email", "address", "secret", "birthdate", "plate", "ip", "host", "username"]
NEW = {"ip", "host", "username"}  # tagged from the seventh set on; the line "without" leaves them out, to compare with older scores


def grade(text: str, a: int, b: int, hidden: list[tuple[int, int]]) -> str:
    """Hidden, partly hidden or missed, looking only at the letters and digits that identify someone."""
    seen = left = 0
    for m in re.finditer(r"\w+", text[a:b]):
        if key(m.group()) in TITLES:
            continue
        for i in range(a + m.start(), a + m.end()):
            if any(x <= i < y for x, y in hidden):
                seen += 1
            elif text[i].isalnum():
                left += 1
    return "hidden" if not left else "partly" if seen else "missed"


def detection(name: str, show: bool) -> dict:
    count = {k: collections.Counter() for k in KINDS}
    clean = collections.Counter()
    back = 0
    lines = [json.loads(x) for x in (ROOT / name / "detect.jsonl").read_text("utf-8").splitlines() if x.strip()]
    for line in lines:
        text, gold = strip_tags(line["text"])
        found = find(text)
        spans = [(f.start, f.end) for f in found]
        for kind, a, b in gold:
            result = grade(text, a, b, spans)
            count[kind]["items"] += 1
            count[kind][result] += 1
            if result != "hidden":
                asked = [(x, y) for x, y in find_doubtful(text, spans)]
                count[kind]["asked"] += grade(text, a, b, spans + asked) == "hidden"
            if show and result != "hidden":
                print(f"{line['id']} {result:7} {kind:11} {text[a:b]!r}   in ...{text[max(0, a - 35) : b + 25]!r}")
        alarms = [f for f in found if not any(f.start < b and a < f.end for _, a, b in gold)]
        for f in alarms:
            count.setdefault(f.kind, collections.Counter())["alarms"] += 1
            if show:
                print(f"{line['id']} ALARM   {f.kind:11} {f.value!r}   in ...{text[max(0, f.start - 35) : f.end + 25]!r}")
        if not gold:
            clean["texts"] += 1
            clean["touched"] += bool(found)
        wall = Wall()
        back += wall.restore(wall.hide(text).text).text == text
    print(f"\n{name}: {len(lines)} texts\n{'type':12}{'items':>6}{'hidden':>8}{'partly':>8}{'missed':>8}{'false alarms':>14}")
    total = collections.Counter()
    for kind, c in count.items():
        total += c
        if not c:
            continue  # the first sets have no birth dates or plates
        print(f"{kind:12}{c['items']:6}{c['hidden']:8}{c['partly']:8}{c['missed']:8}{c['alarms']:14}")
    print(f"{'all':12}{total['items']:6}{total['hidden']:8}{total['partly']:8}{total['missed']:8}{total['alarms']:14}")
    if any(count.get(k, {}).get("items") for k in NEW):
        old = sum((c for k, c in count.items() if k not in NEW), collections.Counter())
        print(f"{'without*':12}{old['items']:6}{old['hidden']:8}{old['partly']:8}{old['missed']:8}{old['alarms']:14}   {100 * old['hidden'] / old['items']:.1f}%   (*without ip, host and username)")
    print(f"not fully hidden, but the page asks about them: {total['asked']}")
    print(f"fully hidden: {100 * total['hidden'] / total['items']:.1f}%")
    print(f"texts with nothing private: {clean['texts']}, of which something was hidden in {clean['touched']}")
    print(f"unchanged stand-ins restored to exactly the original text: {back} of {len(lines)}")
    return {k: dict(c) for k, c in count.items()}


def fixed_wall() -> Wall:
    """The table the answers were written against (bench/README.md)."""
    from cloak.wall import Entry

    wall = Wall()
    for group, ar, en, s_ar, s_en in [
        ("woman", "سارة", "Sarah", "لجين", "Lujain"), ("man", "خالد", "Khalid", "فراس", "Firas"), ("man", "عمر", "Omar", "مازن", "Mazen"),
        ("family", "القحطاني", "Al-Qahtani", "الياسميني", "Al-Yasmini"), ("family", "الدوسري", "Al-Dossari", "المرجاني", "Al-Murjani"),
        ("western-first", "", "Emily", "روينا", "Rowena"), ("western-family", "", "Carter", "آشكومب", "Ashcombe"),
    ]:
        known = lexicon()[key(en)]
        entry = Entry("person", {k: v for k, v in (("ar", ar), ("en", en)) if v}, {"ar": s_ar, "en": s_en}, group=group)
        entry.other = {"ar": known.arabic, "en": known.latin}  # as Wall does for a name typed in one script only
        wall.entries.append(entry)
    for n, kind, real in [
        (101, "phone", "0551234567"), (102, "national_id", "1000022010"), (103, "iban", "SA5280000000129944532028"), (104, "email", "sarah.q@noorclinic.sa"),
        (105, "address", "حي النرجس، شارع الندى 12"), (106, "address", "14 Palm Street, Flat 3"), (107, "secret", "sk-test-9fK2mQ7xLw4ZrT8vBn3C"),
        (108, "birthdate", "14/03/1998"), (109, "plate", "ح د ر 4821"),
    ]:
        wall.entries.append(Entry(kind, {"": real}, {"": ""}, number=n, sent="local"))
    return wall


def answers(name: str, show: bool) -> dict:
    path = ROOT / name / "answers.jsonl"
    if not path.exists():
        return {}
    count: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for line in map(json.loads, path.read_text("utf-8").splitlines()):
        got = fixed_wall().restore(line["answer"])
        ok = got.text == line["expected"]
        count[line["kind"]]["answers"] += 1
        count[line["kind"]]["right"] += ok
        count[line["kind"]]["right except capitals"] += got.text.lower() == line["expected"].lower()
        count[line["kind"]]["wrong, but warned"] += not ok and bool(got.leftovers)
        if show and not ok:
            print(f"{line['id']} {line['kind']}\n  answer   {line['answer']!r}\n  expected {line['expected']!r}\n  got      {got.text!r}\n  warned   {got.leftovers}")
    print(f"\n{name}: chatbot answers restored exactly as expected")
    for kind in ("exact", "changed", "none"):
        print(f"  {kind:8}{count[kind]['right']:3} of {count[kind]['answers']}   (if capitals do not matter: {count[kind]['right except capitals']})")
    return {k: dict(c) for k, c in count.items()}


if __name__ == "__main__":
    which = next((a for a in sys.argv[1:] if not a.startswith("-")), "practice")
    show = "--show" in sys.argv
    result = {"detection": detection(which, show), "answers": answers(which, show)}
    if "--json" in sys.argv:
        (ROOT / which / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
