import threading
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer

from medevidence_agentbench import web


def fake(text, drugs, lang):
    return [{"claim": text, "drug": drugs[0], "label": "contradicted", "evidence": "Avoid in the third trimester.",
             "plain": "The label says otherwise.", "section": "Pregnancy"}]


def test_form_and_card():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), web.handler(fake))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}/"
    try:
        assert "Check a medicine claim" in urllib.request.urlopen(base).read().decode()
        data = urllib.parse.urlencode({"drugs": "ibuprofen", "text": "safe in late pregnancy <b>", "lang": "en"})
        out = urllib.request.urlopen(base, data=data.encode()).read().decode()
        assert "Result" in out and "#D62828" in out and "safe in late pregnancy &lt;b&gt;" in out
    finally:
        srv.shutdown()


def test_dailymed_down():
    def broken(*a):
        raise OSError("offline")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), web.handler(broken))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        data = urllib.parse.urlencode({"drugs": "x", "text": "y"}).encode()
        out = urllib.request.urlopen(f"http://127.0.0.1:{srv.server_port}/", data=data).read().decode()
        assert "Could not check against DailyMed" in out
    finally:
        srv.shutdown()
