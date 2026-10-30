"""Prova senza server dell'avvio dei 4 profili: cosa parte, con quale comando, in che ordine.
_spawn, _porta_aperta e _attendi_porta sono finti: nessun processo, nessuna porta.
Uso: python scripts/leggero/test_boot_ordine.py   (exit 0 = ok)"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "boot"))
import vergilius_boot as b  # noqa: E402

# workspace finto: frontend SB con build piu' recente dei sorgenti (nessuna build lanciata)
ws = Path(tempfile.mkdtemp())
fe = ws / "shadowbroker" / "frontend"
(fe / "src").mkdir(parents=True)
(fe / "src" / "a.ts").write_text("x")
(fe / "package.json").write_text("{}")
(fe / ".next").mkdir()
(fe / ".next" / "BUILD_ID").write_text("id")
b.WORKSPACE = ws
b.LOG_DIR = ws / "logs"

eventi: list = []


def finto_spawn(nome, comando, *, cwd, porta, env=None):
    eventi.append(("spawn", nome, comando))


def finto_attendi(porta, timeout):
    eventi.append(("attendi", porta))
    return True


b._spawn = finto_spawn
b._attendi_porta = finto_attendi
b._porta_aperta = lambda porta: False
b._impostazioni_odysseus = lambda: {}


def corri(profilo):
    eventi.clear()
    b._attiva(profilo)
    return list(eventi)


def nomi(ev):
    return [e[1] for e in ev if e[0] == "spawn"]


NODE_FE = ["node", "node_modules/next/dist/bin/next", "start"]

# shadowbroker: solo SB, frontend senza npm/cmd davanti
ev = corri(b.P_SB)
assert nomi(ev) == ["sb-backend", "sb-frontend"], nomi(ev)
assert [e[2] for e in ev if e[1] == "sb-frontend"] == [NODE_FE]

# vergilius-chat: niente ShadowBroker, nessun comando npm
ev = corri(b.P_CHAT)
assert nomi(ev) == ["llama-swap", "chromadb", "odysseus"], nomi(ev)

# lite: router e Chroma partono PRIMA del frontend SB (la build SB non li ritarda)
ev = corri(b.P_LITE)
n = nomi(ev)
assert n.index("llama-swap") < n.index("sb-backend") and n.index("chromadb") < n.index("sb-frontend"), n
assert n[-1] == "odysseus" and "pockettts" not in n and "voice-bridge" not in n, n
assert [e[2] for e in ev if e[1] == "sb-frontend"] == [NODE_FE]

# full: lite + voce, Odysseus ultimo
ev = corri(b.P_FULL)
n = nomi(ev)
assert n[-1] == "odysseus" and {"pockettts", "voice-bridge", "sb-backend", "sb-frontend", "llama-swap", "chromadb"} <= set(n), n

# nessun profilo lancia npm.cmd per lo start (la build, se serve, resta npm run build)
for p in b.PROFILI:
    assert not any(e[0] == "spawn" and "npm.cmd" in e[2] for e in corri(p)), p

# health SB: risposta valida = pronto, nessuna risposta = non pronto
b._json_url = lambda url, timeout=0.6: {"status": "ok"} if url.endswith("/api/health") else None
assert b._sb_pronto() is True
b._json_url = lambda url, timeout=0.6: None
assert b._sb_pronto() is False
# stato(): sb-backend pronto solo se /api/health risponde, anche con la porta 8000 aperta
b._PROFILO = b.P_SB
b._porta_aperta = lambda porta: True
b._feed_sb = lambda *k: True
b._json_url = lambda url, timeout=0.6: None
sb = {c["id"]: c["status"] for c in b.stato()["components"]}
assert sb["sb-backend"] == "loading" and sb["sb-frontend"] == "ready", sb
b._json_url = lambda url, timeout=0.6: {"status": "ok"}
assert {c["id"]: c["status"] for c in b.stato()["components"]}["sb-backend"] == "ready"

# loader: Odysseus (T22: 73-116 s dal proprio avvio) non deve essere "lento" a 60 s; soglia sopra il massimo misurato
import re  # noqa: E402
html = (Path(b.__file__).parent / "boot.html").read_text(encoding="utf-8")
soglie = dict(re.findall(r"'([\w-]+)':\s*(\d+)", re.search(r"SOGLIA_LENTO = \{(.*?)\}", html).group(1)))
assert int(soglie["odysseus"]) >= 116.2 * 1.25 and int(soglie["odysseus-warmup"]) >= 116.2 * 1.25, soglie
assert "SOGLIA_LENTO[c.id] || SOGLIA_LENTO_DEF" in html and "SOGLIA_LENTO_DEF = 60" in html
print("ok: 4 profili, ordine, comandi, readiness SB, soglie loader")
