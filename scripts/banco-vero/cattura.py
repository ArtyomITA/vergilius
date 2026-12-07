r"""Banco vero, passo 1 (una volta sola): registra il payload ESATTO che Odysseus manda al modello al primo giro.

Odysseus deve girare con ODYSSEUS_BANCO_CATTURA=1 (e ODYSSEUS_LLM_DUMP acceso): llm_core salva il payload e
risponde a vuoto senza chiamare il modello, quindi il turno finisce subito e nessuno strumento parte.
Ogni domanda in una sessione nuova (niente storia di altre domande), stessi chip della chat vera:
Intelligence + Financial + Vista + Computer + Browser. La sessione si cancella dopo la cattura.

Uso:  odysseus\venv\Scripts\python.exe -X utf8 scripts\banco-vero\cattura.py [--dir catture] [--casi v1,n2]
Il banco (banco_vero.py) poi gira SENZA Vergilius: legge queste catture e parla solo con llama-swap.
"""
import argparse
import glob
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

QUI = Path(__file__).parent
sys.path.insert(0, str(QUI))
sys.path.insert(0, str(QUI.parent))
from casi import CASI  # noqa: E402
import prova_e2e_agente as e2e  # noqa: E402  (login, sessione, form: stesso percorso del browser)

DUMP = Path(os.getenv("ODYSSEUS_LLM_DUMP", "D:/assistenteeee/logs/llm-dump-30nov"))
CHIP = {"osint_mode": "true", "financial_mode": "true", "vista_mode": "true", "computer_mode": "true",
        "browser_mode": "true"}


def cattura_una(opener, endpoint, modello, caso):
    with e2e._post_form(opener, "/api/session", {"name": f"banco-vero {caso['id']}", "endpoint_id": endpoint,
                                                 "model": modello}, timeout=60) as r:
        s = json.loads(r.read().decode())
    sid = s.get("session_id") or s.get("id") or s.get("session")
    t0 = time.time() - 1
    try:
        r = e2e._post_form(opener, "/api/chat_stream", {
            "message": caso["domanda"], "session": sid, "background_learning": "off", "mode": "agent",
            "plan_mode": "false", "allow_bash": "false", "use_rag": "false", "allow_web_search": "false", **CHIP},
            timeout=300)
        testo = ""
        for riga in r:
            riga = riga.decode("utf-8", errors="replace").strip()
            if riga == "data: [DONE]":
                break
            testo += riga[:200]
        trovati = []
        for f in sorted(glob.glob(str(DUMP / "*.json"))):
            if f.endswith(".risposta.json") or os.path.getmtime(f) < t0:
                continue
            p = json.loads(Path(f).read_text(encoding="utf-8"))
            ultimo = next((m for m in reversed(p.get("messages") or []) if m.get("role") == "user"), {})
            if p.get("tools") and caso["domanda"] in str(ultimo.get("content") or ""):
                trovati.append((f, p))
        if not trovati:
            return None, f"nessun payload con strumenti trovato (stream: {testo[:200]})"
        return trovati[0][1], trovati[0][0]
    finally:
        try:
            opener.open(urllib.request.Request(f"{e2e.BASE}/api/session/{sid}", method="DELETE"), timeout=30)
        except Exception as ex:  # noqa: BLE001
            print(f"  sessione {sid} non cancellata: {ex}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="catture")
    ap.add_argument("--casi", default="")
    a = ap.parse_args()
    out = QUI / a.dir
    out.mkdir(exist_ok=True)
    opener = e2e._client()
    utente, password = e2e._leggi_credenziali()
    e2e._post_json(opener, "/api/auth/login", {"username": utente, "password": password})
    eps = e2e._get_json(opener, "/api/model-endpoints")
    lista = eps if isinstance(eps, list) else (eps.get("endpoints") or eps.get("items") or [])
    ep = next((e for e in lista if "8012" in str(e.get("base_url") or "")), lista[0])
    casi = [c for c in CASI if not a.casi or c["id"] in a.casi.split(",")]
    for c in casi:
        p, fonte = cattura_una(opener, ep["id"], "lfm", c)
        if p is None:
            print(f"{c['id']:4} NO  {fonte}")
            continue
        p["_banco"] = {"id": c["id"], "domanda": c["domanda"], "catturato": time.strftime("%Y-%m-%d %H:%M"),
                       "dump": os.path.basename(fonte)}
        (out / f"{c['id']}.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
        nomi = [t["function"]["name"] for t in p["tools"]]
        print(f"{c['id']:4} ok  {len(p['messages'])} messaggi, {len(nomi)} strumenti, system {len(p['messages'][0]['content'])} car.")


if __name__ == "__main__":
    main()
