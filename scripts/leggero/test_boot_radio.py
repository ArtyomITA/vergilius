"""Prova del passo "Radio" del boot (T43): rotte /api/radio e /api/radio/scarica, controlli Host/Origin/Content-Type,
file grande solo con confirm, sezione nascosta se manca il registro. Server del boot vero su una porta libera,
server di file finto in locale, cartella dati temporanea: nessuna rete, nessun file FCC.
Uso: python scripts/leggero/test_boot_radio.py   (exit 0 = ok)"""
import http.client
import json
import re
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "boot"))
import vergilius_boot as b  # noqa: E402

# il registro vive in ShadowBroker: nel worktree di prova lo si prende da dove sta, altrimenti dal workspace
MODULO = next((p for p in (b.RADIO_DATI_PY, Path("E:/vergilius-wt/sb-b/backend/services/radio_dati.py")) if p.is_file()), None)
assert MODULO, "radio_dati.py non trovato: serve ShadowBroker con il ramo sb-t43"

CORPO = b"licenza;frequenza\n" + b"x;145.500\n" * 2000


class File(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Length", str(len(CORPO)))
        self.end_headers()
        self.wfile.write(CORPO)


falliti: list[str] = []


def ok(cond, nome):
    print(("ok   " if cond else "FAIL ") + nome)
    if not cond:
        falliti.append(nome)


file_srv = ThreadingHTTPServer(("127.0.0.1", 0), File)
threading.Thread(target=file_srv.serve_forever, daemon=True).start()
cartella = Path(tempfile.mkdtemp())


def voce(ident, **kw):
    base = {"id": ident, "name": "File " + ident, "via": "wizard", "countries": ["Testland"], "file": ident + ".csv",
            "download_url": f"http://127.0.0.1:{file_srv.server_port}/f", "hosts": ["127.0.0.1"], "size_bytes": len(CORPO),
            "licence": "libera", "used_by": ["radio_networks_near"], "read_by": []}
    base.update(kw)
    return base


REG = [voce("piccolo"), voce("grande", needs_ok=True),
       {"id": "repo", "name": "Dal repo", "via": "repo", "repo_path": "boot/boot.html", "licence": "x", "used_by": [], "read_by": []},
       {"id": "rete", "name": "Online", "via": "online", "licence": "x", "used_by": [], "read_by": []}]

# --- senza il file del registro: sezione nascosta, il boot non si rompe ---
b.RADIO_DATI_PY = RAIZ / "non-esiste" / "radio_dati.py"
b._RADIO = None
s = b.radio_stato()
ok(s["available"] is False and "registro" in s["reason"], "senza radio_dati.py: available=false con motivo")

# --- con il registro, ma pilotato su cartella e voci finte ---
b.RADIO_DATI_PY = MODULO
b._RADIO = None
m = b._radio()
m.load_registry = lambda: REG
m.data_dir = lambda: cartella
m.BACKEND = RAIZ  # le voci "repo" cercano il file qui

srv = ThreadingHTTPServer(("127.0.0.1", 0), b.H)
b.PORTA = srv.server_port
threading.Thread(target=srv.serve_forever, daemon=True).start()
HOST = f"127.0.0.1:{b.PORTA}"


def chiama(metodo, percorso, corpo=None, host=HOST, origin=None, ctype="application/json"):
    c = http.client.HTTPConnection("127.0.0.1", b.PORTA, timeout=10)
    h = {"Host": host}
    if origin:
        h["Origin"] = origin
    if corpo is not None:
        h["Content-Type"] = ctype
    c.request(metodo, percorso, body=json.dumps(corpo) if corpo is not None else None, headers=h)
    r = c.getresponse()
    dati = r.read()
    c.close()
    try:
        return r.status, json.loads(dati)
    except ValueError:
        return r.status, dati


st, j = chiama("GET", "/api/radio")
ok(st == 200 and j["available"] is True and j["dir"] == str(cartella), "GET /api/radio: disponibile, cartella giusta")
stati = {i["id"]: i["state"] for i in j["items"]}
ok(stati == {"piccolo": "missing", "grande": "missing", "repo": "in_repo", "rete": "online"}, f"stati iniziali {stati}")
ok(j["download"]["phase"] == "idle" and isinstance(j["free_bytes"], int), "nessuno scarico in corso, spazio libero noto")

# --- CSRF / DNS rebinding ---
ok(chiama("GET", "/api/radio", host="evil.example:7001")[0] == 403, "GET con Host estraneo: 403")
ok(chiama("POST", "/api/radio/scarica", {"id": "piccolo"}, origin="http://evil.example")[0] == 403, "POST con Origin estraneo: 403")
ok(chiama("POST", "/api/radio/scarica", {"id": "piccolo"}, ctype="text/plain")[0] == 403, "POST non json (form cross-site): 403")
ok(chiama("POST", "/api/radio/scarica", {"id": "piccolo"}, host="rebind.example")[0] == 403, "POST con Host estraneo: 403")
ok(not (cartella / "piccolo.csv").exists() and not (cartella / "piccolo.csv.part").exists(), "i 403 non hanno scaricato nulla")

# --- rifiuti ---
st, j = chiama("POST", "/api/radio/scarica", {"id": "grande"}, origin=f"http://{HOST}")
ok(st == 422 and "explicit yes" in j["detail"], "file grande senza confirm: 422")
st, j = chiama("POST", "/api/radio/scarica", {"id": "grande", "confirm": "true"})
ok(st == 422, "confirm come stringa non vale: 422")
ok(chiama("POST", "/api/radio/scarica", {"id": "repo"})[0] == 422, "voce non scaricabile: 422")
ok(chiama("POST", "/api/radio/scarica", {"id": ["x"]})[0] == 422, "id non stringa: 422")
ok(chiama("POST", "/api/radio/scarica", [1, 2])[0] == 422, "corpo non oggetto: 422")
ok(not (cartella / "grande.csv").exists() and not (cartella / "grande.csv.part").exists(), "il file grande non e' partito")

import socket  # noqa: E402
with socket.create_connection(("127.0.0.1", b.PORTA), timeout=10) as so:
    riga = "\r\n".join(["POST /api/radio/scarica HTTP/1.1", f"Host: {HOST}", "Content-Type: application/json",
                         "Content-Length: abc", "Connection: close", "", ""])
    so.sendall(riga.encode())
    prima = so.recv(200)
ok(prima.startswith(b"HTTP/1.0 422") or prima.startswith(b"HTTP/1.1 422"), "Content-Length non numerico: 422, il boot non cade")

# --- scarico vero (locale) del piccolo ---
st, j = chiama("POST", "/api/radio/scarica", {"id": "piccolo"}, origin=f"http://localhost:{b.PORTA}")
ok(st == 200 and j["id"] == "piccolo", "POST piccolo: parte")
for _ in range(100):
    st, j = chiama("GET", "/api/radio")
    if j["download"]["phase"] in ("done", "error"):
        break
    time.sleep(0.1)
ok(j["download"]["phase"] == "done", f"scarico finito ({j['download']})")
ok((cartella / "piccolo.csv").read_bytes() == CORPO and (cartella / "piccolo.csv.json").is_file(), "file identico e sidecar sha256")
ok({i["id"]: i["state"] for i in j["items"]}["piccolo"] == "present", "stato present dopo lo scarico")
ok(chiama("POST", "/api/radio/scarica", {"id": "piccolo"})[0] == 422, "gia' presente: 422")

# --- il grande con confirm=true parte (ed e' l'unico modo) ---
st, j = chiama("POST", "/api/radio/scarica", {"id": "grande", "confirm": True})
ok(st == 200, "grande con confirm=true: parte")
for _ in range(100):
    if chiama("GET", "/api/radio")[1]["download"]["phase"] in ("done", "error"):
        break
    time.sleep(0.1)
ok((cartella / "grande.csv").is_file(), "grande scaricato")

# --- un altro scarico in corso: 409 ---
m._progress.update(id="altro", phase="downloading")
(cartella / "piccolo.csv").unlink()
st, j = chiama("POST", "/api/radio/scarica", {"id": "piccolo"})
ok(st == 409 and "another download" in j["detail"], "scarico in corso: 409")

# --- la pagina porta il passo, nascosto di default e senza bloccare i profili ---
html = (RAIZ / "boot" / "boot.html").read_text(encoding="utf-8")
ok('id="radio" hidden' in html and "<details" in html, "boot.html: sezione Radio nascosta di default, chiusa")
ok("confirm: !!it.needs_ok" in html and "window.confirm(" in html, "boot.html: i file grandi chiedono prima conferma")
ok(html.count("radioCarica()") >= 2 and "fetch('/api/radio'" in html, "boot.html: legge /api/radio")
tag = re.search(r'<details[^>]*id="radio"[^>]*>', html).group(0)
ok(not re.search(r"\bopen\b", tag), "boot.html: il tag <details> del passo Radio non ha l'attributo open (chiuso)")
funzione = html[html.index("function radioScarica("):]
guardia = re.search(r"if \(it\.needs_ok && !window\.confirm\([^;]*\)\) return;", funzione)
ok(guardia and guardia.end() < funzione.index("fetch('/api/radio/scarica'"), "boot.html: la conferma (se rifiutata, si esce) viene PRIMA della richiesta di scarico")

srv.shutdown()
file_srv.shutdown()
print(f"\n{len(falliti)} falliti" if falliti else "\ntutto ok")
sys.exit(1 if falliti else 0)
