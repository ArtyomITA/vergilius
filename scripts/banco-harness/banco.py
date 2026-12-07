"""Banco harness (1 dic 2026): stesse domande, varianti diverse di prompt e strumenti, stesso modello.
Esegue DAVVERO gli strumenti di sola lettura (osint_* di lettura, fin_*, calcola) e SIMULA quelli che agirebbero
(PC, browser, mappa, memoria, schermo, web senza SearXNG), cosi' il banco non tocca niente del PC.
Uso: odysseus\\venv\\Scripts\\python.exe -X utf8 banco.py V0 V1 V2 V3 [--gruppi replay,misto] [--casi r1,r7] [--rip 3]
Opzioni di variante (5 dic): +f risposta finale forzata senza strumenti a giri finiti (smolagents provide_final_answer),
+g guardia: stessa chiamata non rieseguita, web al massimo 2 volte. Ogni riga salva i messaggi interi (pensiero compreso).
Risultati: risultati/<variante>.jsonl (riprende i casi gia' fatti), tabella finale a schermo.
"""
import argparse
import asyncio
import json
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
import time
import urllib.error
import urllib.request
from pathlib import Path

QUI = Path(__file__).parent
sys.path.insert(0, str(QUI))
sys.path.insert(0, "d:/assistenteeee/odysseus")
os.chdir("d:/assistenteeee/odysseus")

from casi import CASI, in_inglese  # noqa: E402
from varianti import variante, strumenti_della_categoria  # noqa: E402

URL = os.getenv("BANCO_URL", "http://127.0.0.1:8012/v1/chat/completions")
MODELLO = os.getenv("BANCO_MODELLO", "lfm")
GIRI_MAX = 6
CONTESTO = ("[Context — current date/time, refreshed each turn; not part of your instructions]\n## Current date and time\n"
            "Today is Tuesday, December 1, 2026 (2026-12-01). User local time is 10:00 AM (Europe/Rome, UTC+01:00); "
            "current UTC time is 09:00.\n\n")
VERI = {"fin_mercati", "fin_appalti", "fin_insider", "fin_archivio", "calcola"} | {
    "osint_situazione", "osint_notizie", "osint_militare", "osint_allerte", "osint_zona", "osint_dettaglio",
    "osint_cerca", "osint_recon", "osint_rischio", "osint_storico", "osint_geocode", "osint_cyber", "osint_web"}
WEB = {"web_search", "web_fetch", "osint_web"}
SCHERMO = ("Desktop Windows 11. Finestra in primo piano: 'Vergilius - Google Chrome' (chat). Barra delle applicazioni in "
           "basso con icone: Start, Cerca, Esplora file, Chrome, WhatsApp, VS Code, Telegram. Ora 10:00.")


def finto(nome, args):
    """Esito simulato credibile per gli strumenti che agirebbero davvero."""
    if nome == "osint_mappa":
        return json.dumps({"azione": args.get("azione"), "esito": {"dispatched": True, "count": len(args.get("ids") or [1])}})
    if nome in ("vista_schermo", "mcp__windows__Snapshot", "mcp__windows__Screenshot"):
        return SCHERMO + " Elementi: [1] WhatsApp (barra, x=812 y=1052) [2] Chrome (x=760 y=1052) [3] Start (x=24 y=1052)."
    if nome == "vista_trova":
        return json.dumps({"trovato": True, "x": 812, "y": 1052, "etichetta": args.get("cosa") or args.get("target") or "?"})
    if nome.startswith("mcp__windows__"):
        return "Done."
    if nome == "browser_open":
        return "Page: YouTube. Elements: [e12] searchbox 'Search' [e13] button 'Search' [e20] link 'Home'."
    if nome.startswith("browser_"):
        return "OK. Page updated: [e12] searchbox 'Search' [e13] button 'Search' [e31] link 'Documentario: lo spazio profondo'."
    if nome in ("web_search", "web_fetch"):
        # Segnaposto deterministico (SearXNG spento): risultati credibili, uguali per la stessa domanda.
        q = str(args.get("query") or args.get("url") or args.get("urls") or "")
        noti = [(r"pallone|ballon", "Ballon d'Or 2026: Lamine Yamal wins at the Paris ceremony on 27 October 2026."),
                (r"raytheon|rtx", "RTX Corporation (Raytheon): Chairman and CEO Christopher T. Calio."),
                (r"leonardo", "Leonardo S.p.A. (LDO.MI) shares closed at 52.19 EUR on Borsa Italiana."),
                (r"nvda|nvidia", "NVIDIA (NVDA) last traded at 187.40 USD.")]
        testo = next((t for p, t in noti if re.search(p, q, re.I)), f"General overview pages about '{q}'.")
        return json.dumps({"query": q, "results": [
            {"title": testo[:60], "url": "https://www.reuters.com/placeholder-1", "snippet": testo},
            {"title": f"More about {q[:40]}", "url": "https://en.wikipedia.org/wiki/Placeholder", "snippet": testo}]},
            ensure_ascii=False)
    if nome == "manage_memory":
        return json.dumps({"ok": True, "action": args.get("action")})
    if nome == "ask_user":
        return "L'utente risponde: vai pure, fai tu."
    return json.dumps({"ok": True})


FIXTURE = QUI / "fixture.json"   # risultati veri congelati: stesse chiamate -> stessi dati per ogni variante
_fixture = json.loads(FIXTURE.read_text(encoding="utf-8")) if FIXTURE.exists() else {}
_LOCK = threading.Lock()  # --par: fixture e file dei risultati condivisi fra i thread


def esegui(nome, argomenti):
    try:
        args = json.loads(argomenti or "{}")
    except json.JSONDecodeError:
        return "error: arguments are not valid JSON", {}
    if nome in VERI:
        chiave = nome + " " + json.dumps(args, sort_keys=True, ensure_ascii=False)
        if chiave in _fixture:
            return _fixture[chiave], args
        from src.agent_tools import TOOL_HANDLERS
        gestore = TOOL_HANDLERS.get(nome)
        if gestore:
            try:
                r = asyncio.run(gestore(argomenti or "{}", {}))
                esito = str(r.get("output") or r.get("error") or "")[:8000]
            except Exception as e:  # noqa: BLE001
                esito = f"error: {type(e).__name__}: {e}"
            with _LOCK:
                _fixture[chiave] = esito
                FIXTURE.write_text(json.dumps(_fixture, ensure_ascii=False, indent=0), encoding="utf-8")
            return esito, args
    return finto(nome, args), args


import re  # noqa: E402

# Domanda che chiede un dato o un'azione (per +n e +r). Stessa idea di _fresh_data_question di Odysseus, piu' larga.
_AZIONE = re.compile(r"\b(apri|aprimi|mostra|mostrami|centra|zoom|evidenzia|nascondi|cerca|cercami|copia|clicca|"
                     r"scrivi|ricorda|ricordati|quanto|quant[aie]|prezzo|notizi|news|succede|succedendo|vola|volo|"
                     r"aerei|navi|militar|commess|contratt|insider|mspr|titol|borsa|mercat|schermo|vedi|leggi|"
                     r"allarm|chi (e'|è)|dov'?e|tool|usa i)\w*", re.I)


_DEFINIZIONE = re.compile(r"\b(significa|cosa vuol dire|cos'?[eè]\b|definizione|spiegami cos)", re.I)


def serve_azione(testo: str) -> bool:
    """Chiede un dato o un'azione; una definizione ("cosa significa MSPR?") no."""
    return bool(_AZIONE.search(testo or "")) and not _DEFINIZIONE.search(testo or "")


def opzioni(var: str):
    """'V4+n+c+t3000+b1024+r' -> ('V4', {'n': True, 'c': True, 't': 3000, 'b': 1024, 'r': True})"""
    base, *resto = var.split("+")
    op = {}
    for x in resto:
        m = re.fullmatch(r"([a-z])(\d*)", x)
        if m:
            op[m[1]] = int(m[2]) if m[2] else True
    return base, op


def chiedi(messaggi, strumenti, scelta="auto", budget=None):
    corpo = {"model": MODELLO, "messages": messaggi, "tools": strumenti, "tool_choice": scelta,
             "temperature": 0.25, "max_tokens": 12000}
    if budget:
        corpo["reasoning_budget_tokens"] = budget
    req = urllib.request.Request(URL, json.dumps(corpo).encode(), {"Content-Type": "application/json"})
    # server caduto (crash GPU, 502, connessione rifiutata): stessa richiesta rimandata, llama-swap ricarica il modello
    for prova in range(30):
        t = time.time()
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                return json.loads(r.read()), time.time() - t
        except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
            if isinstance(e, urllib.error.HTTPError) and e.code < 500:
                raise
            print(f"  [riprovo {prova + 1}/30 tra 20 s: {e!r:.80}]", flush=True)
            time.sleep(20)
    raise RuntimeError("server giu' dopo 30 tentativi")


def un_caso(caso, var):
    base, op = opzioni(var)
    sistema, strumenti = variante(base, caso["domanda"])
    if caso.get("lingua") == "en":  # --lingua en: stesso prompt, risposta nella lingua della domanda
        sistema = re.sub(r"(?i)\b(reply|answer) in Italian", r"\1 in English", sistema)
    messaggi = [{"role": "system", "content": sistema}]
    for ruolo, testo in caso.get("storia") or []:
        messaggi.append({"role": ruolo, "content": (CONTESTO + testo) if ruolo == "user" else testo})
    messaggi.append({"role": "user", "content": CONTESTO + caso["domanda"]})
    giri, chiamate, testo, t_tot, tok = [], [], "", 0.0, 0
    azione = serve_azione(caso["domanda"])
    vuole_mappa = bool(re.search(r"mapp|evidenzi|nascondi tutto", caso["domanda"], re.I))
    rilanciato = False
    eseguite, web_fatte = set(), 0
    for giro in range(GIRI_MAX):
        # +r: al primo giro, se la domanda chiede un dato o un'azione, la chiamata e' obbligatoria
        scelta = "required" if (op.get("r") and giro == 0 and azione) else "auto"
        try:
            d, s = chiedi(messaggi, strumenti, scelta, op.get("b"))
        except Exception as e:  # noqa: BLE001
            giri.append({"errore": repr(e)[:200]})
            break
        t_tot += s
        tok += (d.get("usage") or {}).get("completion_tokens", 0)
        ch = d["choices"][0]
        m = ch["message"]
        tc = m.get("tool_calls") or []
        giri.append({"s": round(s, 1), "pensiero": len(m.get("reasoning_content") or ""), "fine": ch.get("finish_reason"),
                     "chiamate": [(c["function"]["name"], c["function"].get("arguments", "")[:200]) for c in tc]})
        testo = (m.get("content") or "").strip()
        if not tc:
            fatti = [n for n, _ in chiamate if n != "richiedi_strumenti"]
            # +c: la catena "dati -> mappa" la chiude il codice se l'utente ha chiesto la mappa
            if op.get("c") and vuole_mappa and fatti and "osint_mappa" not in fatti:
                ids = []
                for msg in messaggi:
                    if msg.get("role") == "tool" and isinstance(msg.get("content"), str):
                        ids += re.findall(r'"id":\s*"([a-z]+:[0-9a-f]{4,})"', msg["content"])
                if ids:
                    args = {"azione": "evidenzia", "ids": ids[:10]}
                    chiamate.append(("osint_mappa", args))
                    giri.append({"codice": "osint_mappa evidenzia", "ids": len(ids)})
            # +n: risposta a parole quando serviva agire -> un solo rilancio guidato
            elif op.get("n") and azione and not fatti and not rilanciato:
                rilanciato = True
                messaggi.append({"role": "assistant", "content": m.get("content") or ""})
                messaggi.append({"role": "user", "content": "Do it now with your tools instead of answering in "
                                 "text. If no tool fits, say which one is missing."})
                giri.append({"codice": "rilancio"})
                continue
            # solo per l'analisi: il turno finale col suo pensiero resta nei messaggi salvati
            messaggi.append({"role": "assistant", "content": m.get("content") or "",
                             "reasoning_content": m.get("reasoning_content") or ""})
            break
        a = {"role": "assistant", "content": m.get("content") or "", "tool_calls": tc}
        if m.get("reasoning_content"):
            a["reasoning_content"] = m["reasoning_content"]   # il ragionamento del giro con strumenti resta (Liquid)
        messaggi.append(a)
        for c in tc:
            nome = c["function"]["name"]
            if nome == "richiedi_strumenti":
                try:
                    cat = json.loads(c["function"].get("arguments") or "{}").get("categorie")
                except json.JSONDecodeError:
                    cat = []
                nomi = strumenti_della_categoria(cat if isinstance(cat, list) else [cat])
                contenuto = [{"type": "tool_reference", "name": n, "tool_name": n} for n in nomi] or \
                    "error: unknown category. Valid: " + ", ".join(__import__("varianti").CATEGORIE)
                chiamate.append((nome, cat))
            elif op.get("g") and (nome + (c["function"].get("arguments") or "")) in eseguite:
                contenuto, args = "Already called with these same arguments: the result is above. Use it, or answer.", {}
                chiamate.append((nome, args))
            elif op.get("g") and nome in WEB and web_fatte >= 2:
                contenuto, args = "Search limit reached (2). Answer now with what you found and say what is missing.", {}
                chiamate.append((nome, args))
            else:
                eseguite.add(nome + (c["function"].get("arguments") or ""))
                web_fatte += nome in WEB
                contenuto, args = esegui(nome, c["function"].get("arguments"))
                if op.get("t") and isinstance(contenuto, str) and len(contenuto) > op["t"]:
                    # +tN: risultato tagliato a N caratteri con l'avviso, come fanno gli harness per modelli piccoli
                    contenuto = contenuto[:op["t"]] + f"\n[... cut at {op['t']} chars; ask for details if needed]"
                chiamate.append((nome, args))
            messaggi.append({"role": "tool", "tool_call_id": c.get("id") or nome, "name": nome, "content": contenuto})
    if op.get("f") and not testo and giri and "errore" not in giri[-1]:
        # +f: giri finiti senza risposta -> un'ultima chiamata senza strumenti (smolagents provide_final_answer)
        messaggi.append({"role": "user", "content": "Stop using tools now. Answer the user in Italian with what the tool "
                         "results above say; if something is missing, say so."})
        try:
            d, s = chiedi(messaggi, strumenti, "none", op.get("b"))
            t_tot += s
            m = d["choices"][0]["message"]
            testo = (m.get("content") or "").strip()
            messaggi.append({"role": "assistant", "content": m.get("content") or "",
                             "reasoning_content": m.get("reasoning_content") or ""})
            giri.append({"codice": "risposta forzata", "s": round(s, 1)})
        except Exception as e:  # noqa: BLE001
            giri.append({"errore": repr(e)[:200]})
    return valuta(caso, chiamate, testo) | {"giri": giri, "testo": testo[:400], "s": round(t_tot, 1), "token": tok,
                                            "messaggi": messaggi[1:]}


def valuta(caso, chiamate, testo):
    nomi = [n for n, _ in chiamate if n != "richiedi_strumenti"]
    motivi = []
    if caso.get("nessuno"):
        if nomi:
            motivi.append(f"doveva rispondere senza strumenti, ha chiamato {nomi[:3]}")
    elif caso.get("primo") and (not nomi or nomi[0] not in caso["primo"]):
        motivi.append(f"primo strumento {nomi[0] if nomi else 'nessuno'} (attesi {sorted(caso['primo'])[:4]})")
    i = 0
    for passo in caso.get("sequenza") or []:
        while i < len(nomi) and nomi[i] not in passo:
            i += 1
        if i >= len(nomi):
            motivi.append(f"catena incompleta: manca {sorted(passo)[:3]}")
            break
        i += 1
    mancanti = set(caso.get("tutti") or ()) - set(nomi)
    if mancanti:
        motivi.append(f"mancano {sorted(mancanti)}")
    vietati = set(nomi) & set(caso.get("vietati") or ())
    if vietati:
        motivi.append(f"vietati {sorted(vietati)}")
    if not testo:
        motivi.append("risposta finale vuota")
    return {"ok": not motivi, "motivi": motivi, "nomi": nomi,
            "richieste": [c for n, c in chiamate if n == "richiedi_strumenti"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("varianti", nargs="+")
    ap.add_argument("--gruppi", default="")
    ap.add_argument("--casi", default="")
    ap.add_argument("--rip", type=int, default=1, help="ripetizioni di ogni caso (il rumore fra giri e' 5-6 casi su 46)")
    ap.add_argument("--par", type=int, default=1, help="casi in parallelo (lfm ha 3 slot dal 5 dic)")
    ap.add_argument("--lingua", default="it", choices=("it", "en"), help="en: stesse domande in inglese, file <var>@en")
    a = ap.parse_args()
    casi = [c for c in CASI if (not a.gruppi or c["gruppo"] in a.gruppi.split(","))
            and (not a.casi or c["id"] in a.casi.split(","))]
    if a.lingua == "en":
        casi = [in_inglese(c) for c in casi]
    coda = "@en" if a.lingua == "en" else ""
    (QUI / "risultati").mkdir(exist_ok=True)
    for var in a.varianti:
        f = QUI / "risultati" / f"{var}{coda}.jsonl"
        fatti = {(j["id"], j.get("rip", 0)) for j in map(json.loads, f.read_text(encoding="utf-8").splitlines())}             if f.exists() else set()
        def uno(rip, caso, var=var, f=f):
            r = {"id": caso["id"], "rip": rip, "gruppo": caso["gruppo"], "variante": var + coda} | un_caso(caso, var)
            with _LOCK:
                with f.open("a", encoding="utf-8") as out:
                    out.write(json.dumps(r, ensure_ascii=False) + "\n")
                print(f"{var} {caso['id']:4}#{rip} {'ok ' if r['ok'] else 'NO '} {r['s']:6.1f}s {r['nomi'][:4]} "
                      f"{'; '.join(r['motivi'])[:120]}", flush=True)
        da_fare = [(k, c) for k in range(a.rip) for c in casi if (c["id"], k) not in fatti]
        with ThreadPoolExecutor(max(1, a.par)) as pool:
            list(pool.map(lambda x: uno(*x), da_fare))
    tabella([v + coda for v in a.varianti], {c["id"] for c in casi})


def tabella(varianti, ids):
    print("\nvariante  " + "  ".join(f"{g:>8}" for g in ("replay", "finanza", "osint", "misto", "nuovi", "TOTALE")) + "   s medi")
    for var in varianti:
        f = QUI / "risultati" / f"{var}.jsonl"
        if not f.exists():
            continue
        rr = [json.loads(r) for r in f.read_text(encoding="utf-8").splitlines()]
        rr = [r for r in rr if r["id"] in ids]
        celle = []
        for g in ("replay", "finanza", "osint", "misto", "nuovi", None):
            sub = [r for r in rr if g is None or r["gruppo"] == g]
            celle.append(f"{sum(r['ok'] for r in sub)}/{len(sub)}" if sub else "-")
        sm = sum(r["s"] for r in rr) / max(1, len(rr))
        print(f"{var:8}  " + "  ".join(f"{c:>8}" for c in celle) + f"   {sm:.1f}")


if __name__ == "__main__":
    main()
