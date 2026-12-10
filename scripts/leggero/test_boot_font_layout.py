"""T52 n.19-21: il boot serve da se' i caratteri (niente CORS), l'etichetta lunga va a capo, schermi bassi piu' stretti.
Prova: python scripts/leggero/test_boot_font_layout.py"""
import http.client
import re
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "boot"))
import vergilius_boot as b  # noqa: E402

falliti: list[str] = []


def ok(cond, nome):
    print(("ok   " if cond else "FAIL ") + nome)
    if not cond:
        falliti.append(nome)


cartella = Path(tempfile.mkdtemp())
(cartella / "FiraCode-Regular.woff2").write_bytes(b"wOF2regular")
(cartella / "FiraCode-SemiBold.woff2").write_bytes(b"wOF2semibold")
(cartella / "Inter-Medium.woff2").write_bytes(b"altro carattere: non in lista")
b.FONT_DIR = cartella
srv = ThreadingHTTPServer(("127.0.0.1", 0), b.H)
threading.Thread(target=srv.serve_forever, daemon=True).start()


def get(path):
    c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=10)
    c.request("GET", path)
    r = c.getresponse()
    return r.status, r.getheader("Content-Type"), r.read()


st, ct, corpo = get("/font/FiraCode-Regular.woff2")
ok(st == 200 and ct == "font/woff2" and corpo == b"wOF2regular", "/font/FiraCode-Regular.woff2: 200, font/woff2")
ok(get("/font/FiraCode-SemiBold.woff2?v=1")[2] == b"wOF2semibold", "SemiBold con query: 200")
ok(get("/font/Inter-Medium.woff2")[0] == 404, "un file fuori lista: 404")
ok(get("/font/..%2Fvergilius_boot.py")[0] == 404 and get("/font/../boot.html")[0] == 404, "niente percorsi: 404")
b.FONT_DIR = cartella / "manca"
ok(get("/font/FiraCode-Regular.woff2")[0] == 404, "cartella dei caratteri assente: 404, il boot non cade")
srv.shutdown()

html = (RAIZ / "boot" / "boot.html").read_text(encoding="utf-8")
ok("127.0.0.1:7000/static/fonts" not in html and html.count("url('/font/FiraCode-") == 2, "boot.html: i caratteri vengono da /font/ (stessa origine)")
ok(not re.search(r"\.comp \.lb \{[^}]*(text-overflow|white-space: nowrap)", html), "boot.html: l'etichetta del componente non e' tagliata coi puntini")
blocco = re.search(r"@media \(max-height: 800px\) \{(.*?)\n  \}", html, re.S)
ok(bool(blocco) and ".p { min-height: 0" in blocco.group(1) and ".comp li { padding: 3px 9px; }" in blocco.group(1), "boot.html: regole per schermi bassi (max-height 800px)")

print(f"\n{len(falliti)} falliti" if falliti else "\ntutto ok")
sys.exit(1 if falliti else 0)
