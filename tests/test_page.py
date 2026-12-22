"""The page and the practice chatbot. The server really runs, on a free port."""
import json
import re
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from cloak import Wall, bot, server

TEXT = "أنا سارة القحطاني، جوالي 0551234567 وهويتي 1000022010 وحسابي SA5280000000129944532028. كلموا خالد."


@pytest.fixture(scope="module")
def site():
    running = ThreadingHTTPServer(("127.0.0.1", 0), server.Page)
    threading.Thread(target=running.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{running.server_address[1]}"
    running.shutdown()


def ask(site, path, body=None, headers=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(site + path, data=data, headers={"X-Cloak": server.KEY, **(headers or {})})
    try:
        with urllib.request.urlopen(request, timeout=5) as r:
            return r.status, r.read().decode(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, "", e.headers


def test_page_may_not_load_or_send_anything_elsewhere(site):
    code, page, headers = ask(site, "/")
    policy = headers["Content-Security-Policy"]
    assert code == 200 and "default-src 'none'" in policy and "connect-src 'self'" in policy
    for name in ("/", "/app.css", "/app.js"):
        assert not re.search(r"https?://(?!www\.w3\.org/2000/svg)", ask(site, name)[1])
    assert page.count('spellcheck="false"') == page.count("<textarea")  # some browsers send text away to check its spelling


@pytest.mark.parametrize("headers", [{"X-Cloak": "wrong"}, {"Host": "evil.example"}])
def test_other_websites_are_refused(site, headers):
    assert ask(site, "/api/look", {"text": "x", "talk": "a"}, headers)[0] == 403


def test_only_listed_files_are_served(site):
    assert ask(site, "/names.txt")[0] == 404 and ask(site, "/../wall.py")[0] == 404


def test_too_long_is_refused(site):
    assert ask(site, "/api/look", {"text": "a" * 60_001, "talk": "a"})[0] == 400


def test_typing_leaves_no_trace(site):
    for part in ("Sara", "Sarah Al", "Sarah Alharbi"):
        ask(site, "/api/look", {"text": part, "talk": "typing"})
    assert server.TALKS.get("typing").entries == []


@pytest.mark.parametrize("task", ["reply", "summary", "translate"])
def test_whole_round_trip(site, task):
    _, body, _ = ask(site, "/api/ask", {"text": TEXT, "talk": task, "task": task})
    r = json.loads(body)
    assert not any(real in r["wrote"] for real in ("سارة", "القحطاني", "Sarah", "0551234567", "1000022010", "SA528", "خالد"))
    back = "".join(p["text"] for p in r["pieces"])
    assert ("سارة" in back or "Sarah" in back) and "0551234567" in back and not r["leftovers"] and r["bent"] >= 1


def test_the_reply_goes_to_the_sender():
    sent = Wall().hide("Dear Dr. Khalid,\nMy name is Sarah.\nThanks").text
    assert bot.answer(sent, "reply").startswith("Dear Lujain")


def test_forget(site):
    ask(site, "/api/send", {"text": TEXT, "talk": "gone"})
    ask(site, "/api/forget", {"talk": "gone"})
    assert "gone" not in server.TALKS.walls


def test_chatbot_knows_birth_dates_and_plates():
    sent = Wall().hide("born 14/03/1998, plate LM68 XKP").text
    assert bot.codes(sent) == {"birth": "DATEXXXX101", "plate": "PLATEXXXX102"}
