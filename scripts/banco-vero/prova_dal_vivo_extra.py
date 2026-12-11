r"""Prove dal vivo in piu' (7 dic): domande libere mandate a Odysseus come in chat, una alla volta, con la ricerca web
accesa o spenta. Stampa strumenti con argomenti, secondi e l'inizio della risposta. SOLO letture, web e mappa.
Uso: odysseus\venv\Scripts\python.exe -X utf8 scripts\banco-vero\prova_dal_vivo_extra.py [--web] [--intel] "domanda" ["domanda" ...]
"""
import json
import sys
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))
sys.path.insert(0, str(QUI.parent))
import prova_v7_live as live  # noqa: E402


def main():
    import os
    sys.path.insert(0, "D:/assistenteeee/odysseus")  # come prova_v7_live.main: serve a piano_intento (mostra_sulla_mappa)
    os.chdir("D:/assistenteeee/odysseus")
    web = "--web" in sys.argv
    # --intel: solo Intelligence (come prova_v7_live per i gruppi radio, mesh, sorveglianza...). Senza, il profilo Financial e'
    # acceso e consente solo fin_* e 4 letture OSINT: osint_radio, osint_mesh, osint_intorno ecc. NON arrivano al modello (10 dic: vivo5)
    intel = "--intel" in sys.argv
    domande = [a for a in sys.argv[1:] if a not in ("--web", "--intel")]
    opener = live.e2e._client()
    u, p = live.e2e._leggi_credenziali()
    live.e2e._post_json(opener, "/api/auth/login", {"username": u, "password": p})
    eps = live.e2e._get_json(opener, "/api/model-endpoints")
    lista = eps if isinstance(eps, list) else (eps.get("endpoints") or eps.get("items") or [])
    ep = next((x for x in lista if "8012" in str(x.get("base_url") or "")), lista[0])
    for i, d in enumerate(domande):
        coppie = []
        _, testo, s = live.una(opener, ep["id"], {"id": f"extra{i}", "domanda": d, **({"gruppo": "radio"} if intel else {})},
                              coppie, web=web)
        print(f"\n### {d}  (web {'acceso' if web else 'spento'}, profilo {'Intelligence' if intel else 'Intelligence+Financial'}, {s:.1f}s)")
        for n, a in coppie:
            print(f"  - {n} {json.dumps(a, ensure_ascii=False)[:160]}")
        print("  risposta:", testo[:500].replace("\n", " "), flush=True)


if __name__ == "__main__":
    main()
