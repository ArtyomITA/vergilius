r"""Prova dal vivo di Odysseus con l'harness acceso (6 dic 2026): domande del banco vero mandate all'API vera di Odysseus,
una sessione nuova per domanda, stessi chip del banco. SOLO letture e mappa: niente azioni sul PC (aprirebbero
programmi davvero) e niente memoria (scriverebbe fatti finti nella memoria di Adrian).
Per ogni domanda: strumenti chiamati (dallo stream), lingua della risposta, secondi, esito con le attese del banco.
Uso: odysseus\venv\Scripts\python.exe -X utf8 scripts\banco-vero\prova_v7_live.py [--casi v1,n4,...]
"""
import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))
sys.path.insert(0, str(QUI.parent))
from casi import CASI  # noqa: E402
import prova_e2e_agente as e2e  # noqa: E402

SICURI = ["v1", "v3", "n1", "n2", "n3", "n4", "n7", "n8", "n9", "e1", "e2", "e3", "e5", "t3", "t7", "t8", "i1", "i3",
          "i5", "z1", "z4"]
CHIP = {"osint_mode": "true", "financial_mode": "true", "vista_mode": "true", "computer_mode": "true",
        "browser_mode": "true"}


def una(opener, endpoint, caso, coppie=None, web=False):
    with e2e._post_form(opener, "/api/session", {"name": f"prova-v7 {caso['id']}", "endpoint_id": endpoint,
                                                 "model": "lfm"}, timeout=60) as r:
        _s = json.loads(r.read().decode())
        sid = _s.get("session_id") or _s.get("id") or _s.get("session")
    t0 = time.time()
    strumenti, testo = [], []
    try:
        r = e2e._post_form(opener, "/api/chat_stream", {
            "message": caso["domanda"], "session": sid, "background_learning": "off", "mode": "agent",
            "plan_mode": "false", "allow_bash": "false", "use_rag": "false",
            "allow_web_search": "true" if web else "false", **CHIP},
            timeout=900)
        for riga in r:
            riga = riga.decode("utf-8", errors="replace").strip()
            if not riga.startswith("data:"):
                continue
            pl = riga[5:].strip()
            if pl == "[DONE]":
                break
            try:
                d = json.loads(pl)
            except json.JSONDecodeError:
                continue
            if d.get("type") == "tool_start":
                nome = d.get("tool") or "?"
                try:
                    argi = json.loads(d.get("full_command") or d.get("command") or "{}")
                except json.JSONDecodeError:
                    argi = {}
                argi = argi if isinstance(argi, dict) else {}
                if nome == "mostra_sulla_mappa":  # come nel banco: l'intento conta come dati + mappa
                    from src.harness_v7 import piano_intento
                    dato, dargs = piano_intento(argi)
                    strumenti += [dato, "osint_mappa"]
                    nuove = [(dato, dargs), ("osint_mappa", {"azione": "evidenzia"})]
                else:
                    strumenti.append(nome)
                    nuove = [(nome, argi)]
                if coppie is not None:  # (nome, argomenti) per chi li vuole (prova_modello_finanza --odysseus)
                    coppie.extend(nuove)
            elif d.get("type") == "final_response":  # risposta sostituita (rete della risposta vuota)
                testo = [d.get("content") or ""]
                if d.get("fallback"):
                    strumenti.append("(rete:" + str(d["fallback"]) + ")")
            elif "delta" in d and not d.get("thinking"):
                testo.append(d.get("delta") or "")
    finally:
        try:
            opener.open(urllib.request.Request(f"{e2e.BASE}/api/session/{sid}", method="DELETE"), timeout=30)
        except Exception:  # noqa: BLE001
            pass
    return strumenti, "".join(testo).strip(), time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--casi", default=",".join(SICURI))
    a = ap.parse_args()
    import os
    sys.path.insert(0, "D:/assistenteeee/odysseus")
    os.chdir("D:/assistenteeee/odysseus")
    import banco_vero as b  # valutazione identica al banco
    opener = e2e._client()
    u, p = e2e._leggi_credenziali()
    e2e._post_json(opener, "/api/auth/login", {"username": u, "password": p})
    eps = e2e._get_json(opener, "/api/model-endpoints")
    lista = eps if isinstance(eps, list) else (eps.get("endpoints") or eps.get("items") or [])
    ep = next((x for x in lista if "8012" in str(x.get("base_url") or "")), lista[0])
    ok = 0
    ids = [x for x in a.casi.split(",") if x in SICURI]
    for cid in ids:
        caso = next(c for c in CASI if c["id"] == cid)
        strumenti, testo, s = una(opener, ep["id"], caso)
        v = b.valuta(caso, [(n, {}) for n in strumenti if not n.startswith("(")], testo)
        ok += v["ok"]
        print(f"{cid:4} {'ok' if v['ok'] else 'NO':3} {s:6.1f}s {'L' if v['ok_lingua'] else 'l'} {strumenti[:5]} "
              f"{'; '.join(v['motivi'])[:90]} | {testo[:90]!r}", flush=True)
    print(f"\ndal vivo: {ok}/{len(ids)} giuste")


if __name__ == "__main__":
    main()
