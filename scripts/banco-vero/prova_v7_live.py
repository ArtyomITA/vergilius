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
          "i5", "z1", "z4", "r1", "r2", "r3", "r4", "r5", "r6",
          "c1", "c2", "c3", "c4", "c5", "c6",
          "s3", "s4", "s5", "s6", "s7", "g2", "g3", "g4", "g5", "g6", "k2", "k3", "k4", "k5", "k6", "k7",
          "c7", "c8", "c9", "c10", "c11", "y3", "y4", "y5", "y6", "y7", "y8", "y9", "y10", "y11", "y12", "y13", "y14",
          "u1", "u2", "o1", "o2", "o3", "o4", "o5", "p1", "p2", "p3", "p4", "p5", "p6",
          # 4b (7 dic notte): solo letture. Fuori st2 (cattura = scrive uno snapshot) e so2/so3 (aggiungi = scrive una sorveglianza)
          "ce1", "ce2", "ce3", "ce4", "ce5", "st1", "st3", "st4", "st5", "ri1", "ri2", "ri3", "ri4", "ri5",
          "ra1", "ra2", "ra3", "ra4", "ra5", "ra6", "ra7", "ra8", "ra9", "ra10", "ra11", "sa1", "sa2", "sa3", "sa4", "sa5", "so1", "so4", "so5",
          "sr1", "sr2", "sr3", "sr4", "sr5",
          # vista (7 dic notte, bus della mappa): servono il cruscotto aperto in un browser e il backend SB con il bus
          "vi1", "vi2", "vi3", "vi4", "vi5", "vi6", "vi7", "vi8", "vi9"]  # + o/p (articolo, percorso): letture e vista
CHIP = {"osint_mode": "true", "financial_mode": "true", "vista_mode": "true", "computer_mode": "true",
        "browser_mode": "true"}


def _chip(caso):
    """Recon e telecamere sono strumenti del profilo Intelligence: con Financial acceso (come nel banco) il profilo li spegne
    per scelta, quindi la prova dal vivo di questi casi accende Intelligence da solo (T7/T8, 7 dic notte)."""
    return {**CHIP, "financial_mode": "false"} if caso.get("gruppo") in ("recon", "telecamere", "trappole", "articolo", "percorso", "cerca", "sorveglianza", "storico", "rischio", "radio",
                                                                  "satellite", "sar", "vista") else CHIP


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
            "allow_web_search": "true" if web else "false", **_chip(caso)},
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
    ap.add_argument("--completo", default="", help="file dove scrivere la risposta intera e gli argomenti delle chiamate (D3: leggerle tutte)")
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
        coppie = []
        strumenti, testo, s = una(opener, ep["id"], caso, coppie=coppie)
        v = b.valuta(caso, [(n, x) for n, x in coppie], testo)  # argomenti veri: "chiamata=" li guarda (7 dic notte)
        ok += v["ok"]
        print(f"{cid:4} {'ok' if v['ok'] else 'NO':3} {s:6.1f}s {'L' if v['ok_lingua'] else 'l'} {strumenti[:5]} "
              f"{'; '.join(v['motivi'])[:90]} | {testo[:90]!r}", flush=True)
        if a.completo:
            with open(a.completo, "a", encoding="utf-8") as f:
                f.write(f"=== {cid} {caso.get('domanda', '')}\n" + "".join(f"  CALL {n} {str(x)[:300]}\n" for n, x in coppie) + testo + "\n\n")
    print(f"\ndal vivo: {ok}/{len(ids)} giuste")


if __name__ == "__main__":
    main()
