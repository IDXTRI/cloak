"""Time the engine on normal and hostile input. Usage: python bench/speed.py CASE (or no case to list them)"""
import json
import pathlib
import re
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "src"))
from cloak import Wall  # noqa: E402

normal = "\n".join(re.sub(r"</?[a-z_]+>", "", json.loads(x)["text"]) for x in (ROOT / "practice/detect.jsonl").read_text("utf-8").splitlines())
CASES = {
    "practice": normal, "practice-x5": normal * 5, "digits": "1 " * 20000, "dashes": "1-" * 20000, "one-word": "a" * 40000, "capitals": "Aa " * 13000,
    "district": "حي " * 13000, "streets": "5 Aa Bb Cc Dd " * 3000, "at-signs": "a.@" * 13000, "x": "XX" * 15000, "thanks": "thanks\n\n" * 4000,
    "names": "Sarah محمد " * 3000, "equals": "token=" * 6000,
    "dots": "10." * 13000, "colons": "a1:" * 13000, "hyphens": "AB-" * 13000, "handles": "@a.b_" * 8000, "backslashes": "\\\\ab" * 8000, "commas": "Aa, " * 10000, "lines": "Aa: b\n" * 6000,
    "hosts": "server is " * 4000, "brackets": "tenant (Aa " * 3500,
}
if len(sys.argv) < 2:
    print(*CASES)
else:
    text = CASES[sys.argv[1]]
    Wall().hide("warm up محمد")
    wall, a = Wall(), time.perf_counter()
    out = wall.hide(text)
    b = time.perf_counter()
    wall.restore(out.text)
    print(f"{sys.argv[1]:12} {len(text):6} characters: hide {1000 * (b - a):6.0f} ms, restore {1000 * (time.perf_counter() - b):6.0f} ms")
