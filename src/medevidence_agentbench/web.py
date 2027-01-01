"""A simple page: write a medicine and a claim (or paste a post), see the claim cards with the label's own words.

    python -m medevidence_agentbench.cli serve          # http://127.0.0.1:8796

The label is fetched live from DailyMed (US National Library of Medicine), so the computer needs internet. Each
card shows whether the official label supports the claim, contradicts it or does not say, quotes the label, and
tells the reader to ask a pharmacist or doctor. It is a research aid, not medical advice.
"""

from __future__ import annotations

import html
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FORM = """<h1>Check a medicine claim</h1><p>Against the medicine's official label (DailyMed).</p>
<form method="post"><label>Medicine name(s), comma-separated</label><input name="drugs" required
placeholder="ibuprofen" value="{drugs}"><label>Claim or post (English, Urdu or Roman Urdu)</label>
<textarea name="text" rows="4" required placeholder="Ibuprofen is safe while breastfeeding">{text}</textarea>
<label><input type="radio" name="lang" value="en" checked style="width:auto"> English</label>
<label><input type="radio" name="lang" value="ur-roman" style="width:auto"> Roman Urdu</label>
<button>Check</button></form>"""
STYLE = """body{font-family:system-ui,sans-serif;margin:0;font-size:18px}main{max-width:760px;margin:auto;padding:16px}
h1{color:#1F5AA6}input,textarea{width:100%;font-size:18px;padding:10px;box-sizing:border-box;margin:4px 0 10px}
button{font-size:19px;padding:12px 20px;border:0;border-radius:10px;background:#1F5AA6;color:#fff}
.s{color:#555;font-size:15px}"""


def page(body: str) -> bytes:
    return (f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,"
            f"initial-scale=1'><title>Medicine claim check</title><style>{STYLE}</style></head><body><main>{body}"
            "<p class='s'>A research aid, not medical advice. Ask a pharmacist or doctor about your own medicines."
            "</p></main></body></html>").encode()


def handler(check):
    """check(text, drugs, lang) -> list of rows (as from claims.check_text)."""
    from .claims import card

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code: int, body: bytes):
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            self._send(200, page(FORM.format(drugs="", text="")))

        def do_POST(self):
            n = min(int(self.headers.get("Content-Length") or 0), 200_000)
            f = urllib.parse.parse_qs(self.rfile.read(n).decode("utf-8", "replace"))
            drugs = [d.strip() for d in (f.get("drugs") or [""])[0].split(",") if d.strip()][:5]
            text = (f.get("text") or [""])[0].strip()[:3000]
            lang = (f.get("lang") or ["en"])[0] if (f.get("lang") or ["en"])[0] in ("en", "ur-roman") else "en"
            form = FORM.format(drugs=html.escape(", ".join(drugs)), text=html.escape(text))
            if not drugs or not text:
                return self._send(200, page("<p>Give a medicine name and a claim.</p>" + form))
            try:
                rows = check(text, drugs, lang)
                cards = "".join(card(r) for r in rows) or "<p>No claim about these medicines was found.</p>"
            except Exception as e:  # noqa: BLE001 - DailyMed unreachable or a label that cannot be read
                cards = f"<p>Could not check against DailyMed now ({html.escape(type(e).__name__)}). Try again later.</p>"
            self._send(200, page(form + "<h2>Result</h2>" + cards))
    return H


def live_check(text, drugs, lang):
    from .claims import check_text, label_version
    from .core import DailyMedTool, RetrievalAgent
    tool = DailyMedTool()
    retr = RetrievalAgent(tool)

    def info(drug):
        recs = tool.search(drug)
        sid = recs[0].get("setid") if recs else None
        return label_version(tool.fetch_label(sid)) if sid else {}
    return check_text(text, drugs, retr.retrieve, info, lang)


def serve(port: int = 8796, lan: bool = False) -> None:
    srv = ThreadingHTTPServer(("0.0.0.0" if lan else "127.0.0.1", port), handler(live_check))
    print(f"open http://127.0.0.1:{port}/  (Ctrl+C to stop)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
