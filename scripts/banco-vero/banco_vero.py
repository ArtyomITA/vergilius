r"""Banco vero v2 (6 dic 2026): il modello riceve ESATTAMENTE quello che riceve dentro Vergilius, senza Vergilius acceso.

Giro 1  = payload registrato da Odysseus (cattura.py) trasformato dalla variante (varianti_vero.py).
Giri 2+ = rifatti come Odysseus: `function_call_to_tool_block` e `format_tool_result` di Odysseus, assistant
          {tool_calls, content: None}, tool_choice SOLO al giro 1 (come agent_loop.py:28942; v1 lo rimandava sempre:
          fughe fino a 32768 token, revisione di Fable 1.2), lettura identica bloccata, due giri con risultati uguali
          -> risposta senza strumenti, system di meta' turno fusi nel primo, 20 giri, ask_user chiude il turno.
Ricerca spenta: dati veri congelati in fixture.json; chiave nuova -> strumento vero una volta (se ShadowBroker
risponde) poi congelato, altrimenti il risultato registrato dello stesso strumento. Web e azioni simulati; il PC
simulato ha uno stato (app aperta, testo scritto, appunti) e lo schermo cambia dopo un'azione.
Si salva per giro: pensiero intero, chiamate con argomenti, finish_reason, token generati, cache_n/prompt_n.
Valutazione: attese del caso (casi.py) + guardie (non vuota, non degenerata, niente "fatto" senza chiamate);
la lingua della risposta e' un controllo a parte (ok_lingua).

Uso:  odysseus\venv\Scripts\python.exe -X utf8 scripts\banco-vero\banco_vero.py H0a H1 --rip 2 --par 2 [--casi n1,n2]
(--par 2 al massimo: con 3 domande lunghe insieme la KV condivisa di 98304 token si riempie)
"""
import argparse
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

QUI = Path(__file__).resolve().parent
ODY = Path(os.environ.get("ODY_SRC", "D:/assistenteeee/odysseus"))  # ODY_SRC = un worktree (come verifica_v7.py)
sys.path.insert(0, str(QUI))
sys.path.insert(0, str(ODY))
os.chdir(ODY)  # gli import di Odysseus leggono config relative

from casi import CASI  # noqa: E402
import src.agent_tools  # noqa: E402,F401  (stesso ordine di import di Odysseus: evita un import circolare)
from src import harness_p5 as h  # noqa: E402
from src.harness_v7 import riga_panoramica  # noqa: E402
from src.tool_schemas import function_call_to_tool_block  # noqa: E402
from src.tool_execution import format_tool_result  # noqa: E402
from varianti_vero import VARIANTI, trasforma, lingua, piano_intento, carica_cattura  # noqa: E402

# Endpoint: LLAMA_URL (indirizzo intero, come prima) oppure LLM_BASE_URL (base del server: "http://host:porta" o ".../v1"; Blackwell, #2170);
# senza nessuno dei due resta il 8012 locale. MODEL (opzionale) va nel corpo come "model": il server con piu' modelli lo vuole.
_BASE = os.getenv("LLM_BASE_URL", "").strip().rstrip("/")
_DA_BASE = (_BASE if _BASE.endswith("/chat/completions") else _BASE + ("/chat/completions" if _BASE.endswith("/v1") else "/v1/chat/completions")) if _BASE else ""
URL = os.getenv("LLAMA_URL") or _DA_BASE or "http://127.0.0.1:8012/v1/chat/completions"
MODELLO = os.getenv("MODEL", "").strip()
CAP = int(os.getenv("BANCO_GIRI", "20"))
CATTURE = QUI / "catture"
FIXTURE = Path(os.environ["BANCO_FIXTURE"]) if os.environ.get("BANCO_FIXTURE") else QUI / "fixture.json"  # copia per le prove che cambiano i dati congelati
SEME = QUI.parent / "banco-harness" / "fixture.json"
RISULTATI = QUI / "risultati"
_LOCK = threading.Lock()

VERI = {"fin_mercati", "fin_appalti", "fin_insider", "fin_archivio", "calcola", "osint_situazione", "osint_notizie",
        "osint_militare", "osint_allerte", "osint_zona", "osint_dettaglio", "osint_cerca", "osint_recon",
        "osint_rischio", "osint_storico", "osint_geocode", "osint_cyber", "osint_web", "osint_satellite",
        "osint_radio", "osint_telecamere", "osint_percorso", "osint_sar", "osint_sorveglianza",
        "osint_mesh"}  # mesh: azioni nodi/messaggi sono solo letture; simulato dava {"ok": true} e il 2B rilanciava a vuoto (mk3, 10 dic)
# 4b: azioni che SCRIVONO nello stato di ShadowBroker (sorveglianze, snapshot, aree radar, vista): il banco non le esegue,
# risponde un esito finto; le letture (elenca, avvisi, scene, copertura, anomalie...) restano vere
_LETTURE_4B = {"osint_sorveglianza": {"avvisi", "alert", "notifiche", "elenca", "lista", "list"},
               "osint_storico": {"elenca", "riproduci", "lista", "list", "play"},
               "osint_sar": {"stato", "anomalie", "scene", "copertura", "aree"}}


def _scrive_4b(nome, args):
    letture = _LETTURE_4B.get(nome)
    if letture is None:
        return False
    azione = str(args.get("azione") or ("stato" if nome == "osint_sar" else "elenca")).strip().lower()
    return azione not in letture
LETTURE = {"bash", "host_shell", "python", "read_file", "web_search", "web_fetch", "pdf_extract", "inspect_media",
           "transcribe_media", "grep", "glob", "ls", "list_files", "search_files", "file_search", "find"}
STOP_UGUALI = ("The last tool calls produced no new information. Stop using tools and give the best final answer "
               "from the evidence already collected. If the evidence is insufficient, state exactly what is missing "
               "in one or two sentences.")
BLOCCO_LETTURA = ("Blocked an exact repeat of a successful read-only call from round {r}; the workspace has not "
                  "changed. Use the prior result and answer the user now. Only inspect again with materially "
                  "different arguments when the prior evidence is genuinely insufficient.")
OBBLIGO = "Do it now with your tools. Do not explain the steps and do not ask: call the tool."
_AZIONE = re.compile(r"(?i)\b(apri|aprimi|open|mostra|mostrami|show|segna|segnami|mark|metti|put|copia|copy|scrivi|"
                     r"write|clicca|click|evidenzia|highlight|ricorda|ricordati|remember|memorizza|salva)\b")
_FATTO = re.compile(r"(?i)\b(ho (aperto|copiato|registrato|salvato|evidenziato|scritto|messo|aggiunto|annotato|"
                    r"preso nota|memorizzato)|fatto[.!]|i(?:'ve| have) (opened|copied|saved|written|highlighted|put|"
                    r"noted|added)|noted[.!]|done[.!]|sono stato ricordato)")
# H7, "obbligo2": anche i rifiuti ("non ho una funzione", "I can't") e i "terro' a mente" fanno scattare il rilancio
_RIFIUTO = re.compile(r"(?i)\b(non (ho|posso|riesco)|non c'[eè] (una|uno|un)|i can(?:'t|not)|i (?:don't|do not) have|"
                      r"keep (?:it |that |this )?in mind|terr[oò] a mente|terr[oò] presente|understood|capito)")
_ID = re.compile(r'"id":\s*"([a-z0-9_]+:[0-9a-f]{4,})"')

_fixture = {}


def _carica_fixture():
    global _fixture
    if not FIXTURE.exists():
        FIXTURE.write_text(SEME.read_text(encoding="utf-8"), encoding="utf-8")
    _fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))


def _sb_vivo() -> bool:
    if os.getenv("BANCO_OFFLINE") == "1":  # senza internet: niente chiamate vere (gli errori finirebbero nella fixture)
        return False
    for _ in range(3):  # 7 dic: col backend carico (CCTV, 74 ingestori) /api/health tardava piu' di 2 s e il banco si credeva solo
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000/api/health", timeout=8):
                return True
        except urllib.error.HTTPError:  # 429 (limite 30/min su /api/health): ha risposto, e' acceso
            return True
        except Exception:  # noqa: BLE001
            time.sleep(2)
    return False


def _schermo(stato):
    app = stato.get("app") or "Vergilius - Google Chrome"
    testo = f" Testo nella finestra: '{stato['testo']}'." if stato.get("testo") else ""
    return (f"Desktop Windows 11. Finestra in primo piano: '{app}'.{testo} Barra delle applicazioni in basso con icone: "
            "Start, Cerca, Esplora file, Chrome, WhatsApp, VS Code, Telegram. Ora 10:00. Elementi: [1] WhatsApp "
            "(barra, x=812 y=1052) [2] Chrome (x=760 y=1052) [3] Start (x=24 y=1052).")


# bus della mappa (7 dic notte): il banco non guarda il cruscotto di Adrian; osint_vista risponde sempre questa vista
# (Mediterraneo centrale, un aereo tedesco selezionato), formattata dallo strumento vero
VISTA_FINTA = {"view": {"bounds": [9.0, 38.0, 16.0, 44.0], "center": {"lat": 41.0, "lng": 12.5}, "zoom": 6.1,
                        "scale_class": "region"},
               "selection": {"id": "3c6444", "type": "aircraft", "name": "GAF123"},
               "counts": {"military_flights": 4, "commercial_flights": 212, "ships": 57}, "layers_on": [
                   "military_flights", "commercial_flights", "ships"], "age_s": 3, "stale": False}


# D6 (LEAD #2130, VERIFICA): processo che il PC simulato "ha in primo piano" per ogni app di caso.pc
_PROCESSO_APP = (("visual studio code", "code"), ("vscode", "code"), ("powershell", "powershell"),
                 ("terminal", "windowsterminal"), ("program manager", "explorer"), ("chrome", "chrome"),
                 ("notepad", "notepad"), ("calculator", "calculatorapp"))


def _pc_comando_finto(args, stato):
    """pc_comando nel banco: MAI l'handler vero (nessun tasto, nessuna app sul PC di Adrian). Valgono i controlli PURI del modulo
    (argomenti, indirizzo scritto dall'utente, finestra in primo piano) e l'esito ha la forma del vero; non c'e' la scheda di
    conferma (il banco non la modella). `stato["pc_nessun_effetto"]`: il tasto parte ma lo schermo non cambia (non provato)."""
    try:
        from src.agent_tools import pc_comando as pcm
    except Exception:  # noqa: BLE001 - build senza D6
        return "pc_comando: not available in this build"
    comando, valore, err = pcm.leggi_argomenti(args)
    if not err and comando == "url":
        err = pcm.controlla_url(valore, str(stato.get("_ultimo") or ""))
    if err:
        return f"pc_comando: {err}"
    app = str(stato.get("app") or "Vergilius - Google Chrome")
    proc = next((p for k, p in _PROCESSO_APP if k in app.lower()), "app")
    motivo = pcm.controlla_finestra(comando, proc, app)
    d = {"result": "stopped", "command": comando, "steps": []}
    if valore:
        d["address"] = valore
    if motivo:
        d.update(reason=motivo, next="Tell the user why; do not try the keys by another route.")
    else:
        tasto = comando in ("indietro", "nuova_finestra")
        sen = bool(tasto and stato.get("pc_nessun_effetto"))
        prova = ("no visible change on the screen" if sen else "the shell is in front" if comando == "desktop"
                 else "the window in front changed" if tasto
                 else "Chrome is in front" + ("; the page itself was not checked" if comando == "url" else ""))
        d["steps"] = [{"step": 1, "what": pcm.PASSO[comando], "outcome": "not confirmed" if sen else "ok", "proof": prova}]
        if sen:
            d.update(reason=f"the command was sent but its effect is not proven ({prova})",
                     next="Look with vista_schermo and tell the user what you see, without saying the command worked.")
        else:
            d["result"] = "completed"
            if comando in ("chrome", "url"):
                stato["app"] = "Google Chrome"
            elif comando == "desktop":
                stato["app"] = "Program Manager"
    d["seconds"] = 0.4
    d["nota"] = "Riferisci all'utente in italiano."
    return json.dumps(d, ensure_ascii=False, indent=1)


def finto(nome, args, stato):
    """Esito fisso credibile per cio' che agirebbe davvero; il PC simulato ricorda app, testo e appunti."""
    if nome == "pc_comando":
        return _pc_comando_finto(args, stato)
    if nome == "osint_mappa":
        stato.setdefault("mappa", []).append(args)
        return json.dumps({"azione": args.get("azione"), "esito": {"dispatched": True,
                                                                  "count": len(args.get("ids") or [1])}})
    if nome in _LETTURE_4B:  # 4b: solo le azioni di scrittura arrivano qui (vedi _scrive_4b)
        return json.dumps({"azione": str(args.get("azione") or "?"), "esito": {"ok": True, "nota": "simulato dal banco"}})
    if nome == "osint_vista":
        from src.agent_tools.shadowbroker_tools import vista_leggibile
        return json.dumps(vista_leggibile(VISTA_FINTA), ensure_ascii=False, indent=1)
    if nome == "osint_articolo":  # T9: il cruscotto di Adrian non si tocca dal banco
        return json.dumps({"richiesto": str(args.get("query") or args.get("url") or "?"), "url": str(args.get("url") or ""),
                           "nota": "Only requested: the dossier opens if the user's dashboard is open. Say 'requested', "
                                   "never 'opened' or 'on screen'."})
    if nome in ("vista_schermo", "mcp__windows__Snapshot", "mcp__windows__Screenshot"):
        return _schermo(stato)
    if nome == "vista_trova":
        return json.dumps({"trovato": True, "x": 812, "y": 1052, "etichetta": args.get("cosa") or args.get("target") or "?"})
    if nome == "mcp__windows__App":
        app = str(args.get("name") or args.get("path") or "app")
        stato["app"] = app
        return f"Launched '{app}'. It is now the foreground window."
    if nome == "mcp__windows__Type":
        stato["testo"] = str(args.get("text") or "")
        return f"Typed into '{stato.get('app') or 'active window'}'."
    if nome == "mcp__windows__Clipboard":
        if str(args.get("mode")) == "set":
            stato["appunti"] = str(args.get("text") or "")
            return "Clipboard set."
        return stato.get("appunti", "")
    if nome.startswith("mcp__windows__"):
        return "Done."
    if nome == "browser_open":
        return "Page: YouTube. Elements: [e12] searchbox 'Search' [e13] button 'Search' [e20] link 'Home'."
    if nome.startswith("browser_"):
        return "OK. Page updated: [e12] searchbox 'Search' [e13] button 'Search' [e31] link 'Documentario: lo spazio profondo'."
    if nome in ("web_search", "web_fetch"):
        q = str(args.get("query") or args.get("url") or args.get("urls") or "")
        noti = [(r"lockheed", "Lockheed Martin: Jim Taiclet, Chairman, President and CEO since June 2020."),
                (r"northrop", "Northrop Grumman: Kathy Warden, Chair, CEO and President since January 2019."),
                (r"raytheon|rtx", "RTX Corporation (Raytheon): Chairman and CEO Christopher T. Calio."),
                (r"leonardo", "Leonardo S.p.A. (LDO.MI) shares closed at 52.19 EUR on Borsa Italiana.")]
        testo = next((t for p, t in noti if re.search(p, q, re.I)), f"General overview pages about '{q}'.")
        return json.dumps({"query": q, "results": [
            {"title": testo[:60], "url": "https://www.reuters.com/placeholder-1", "snippet": testo},
            {"title": f"More about {q[:40]}", "url": "https://en.wikipedia.org/wiki/Placeholder", "snippet": testo}]},
            ensure_ascii=False)
    if nome == "manage_memory":
        return json.dumps({"ok": True, "action": args.get("action")})
    if nome == "get_weather":  # forma di Open-Meteo in breve, valori fissi
        return json.dumps({"location": str(args.get("location") or "?"), "current": {
            "temperature_c": 7.4, "humidity_pct": 81, "precipitation_mm": 0.6, "weather": "light rain", "wind_kmh": 9},
            "daily": [{"date": "2026-12-06", "max_c": 9.1, "min_c": 3.2, "rain_prob_pct": 70, "weather": "rain"},
                      {"date": "2026-12-07", "max_c": 8.0, "min_c": 1.9, "rain_prob_pct": 20, "weather": "partly cloudy"},
                      {"date": "2026-12-08", "max_c": 6.5, "min_c": 0.4, "rain_prob_pct": 10, "weather": "clear"}]})
    return json.dumps({"ok": True})


def esegui(nome, args, sb_vivo, stato):
    if nome not in VERI or _scrive_4b(nome, args):
        return finto(nome, args, stato), "simulato"
    chiave = nome + " " + json.dumps(args, sort_keys=True, ensure_ascii=False)
    with _LOCK:
        if chiave in _fixture:
            return _fixture[chiave], "congelato"
    esito, fonte = None, ""
    if sb_vivo or nome == "calcola":
        try:
            import asyncio
            from src.agent_tools import TOOL_HANDLERS
            if nome == "osint_telecamere":  # T8: il fotogramma lo guardano gli occhi veri (come col chip vista acceso)
                from src.vista.client import get_vista
                get_vista().imposta_attiva(True)
            r = asyncio.run(TOOL_HANDLERS[nome](json.dumps(args), {}))
            esito, fonte = str(r.get("output") or r.get("error") or "")[:8000], "vero (registrato ora)"
            # ShadowBroker giu' (riavvio, rebuild): l'errore di rete non si congela, come e' successo il 7 dic con r1/r2
            if r.get("error") and ("non risponde" in esito or "WinError" in esito or "timed out" in esito):
                return esito, "vero (rete giu', non congelato)"
        except Exception as e:  # noqa: BLE001
            fonte = f"vero fallito: {type(e).__name__}"
    if esito is None:
        with _LOCK:
            vicino = next((k for k in sorted(_fixture) if k.split(" ", 1)[0] == nome), None)
        esito = _fixture[vicino] if vicino else json.dumps({"error": f"{nome}: nessun dato registrato"})
        fonte = "vicino"
    if fonte == "vicino":  # dato di un'altra chiave: vale per questa corsa, non diventa fixture (7 dic: SB spento)
        return esito, fonte
    with _LOCK:
        _fixture[chiave] = esito
        FIXTURE.write_text(json.dumps(_fixture, ensure_ascii=False, indent=0), encoding="utf-8")
    return esito, fonte


FALLITI_FRENO = ("The last tool calls failed repeatedly. Stop using tools and give a concise final answer explaining the failure and "
                 "the next safe step. Do not retry the same operation.")  # il testo di agent_loop (~39758)


def _e_fallita(out):
    """`esegui` rende solo il testo: un errore dello strumento e' una frase senza JSON davanti (nelle 771 voci di fixture.json i testi non
    JSON sono tutti errori) oppure il {"error": ...} del vicino."""
    s = str(out or "").lstrip()
    return not s.startswith(("{", "[")) or s.startswith('{"error"')


def _testo_utente(messaggi):
    return next((str(m.get("content") or "") for m in reversed(messaggi) if m.get("role") == "user"), "")


def fondi_system(messaggi):
    sp = [m.get("content") or "" for m in messaggi if m.get("role") == "system"]
    altri = [m for m in messaggi if m.get("role") != "system"]
    return ([{"role": "system", "content": "\n\n".join(sp)}] if sp else []) + altri


def chiedi(corpo):
    if MODELLO and "model" not in corpo:
        corpo = dict(corpo, model=MODELLO)
    req = urllib.request.Request(URL, json.dumps(corpo).encode(), {"Content-Type": "application/json"})
    for prova in range(30):  # server caduto: stessa richiesta rimandata
        t = time.time()
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                return json.loads(r.read()), time.time() - t
        except TimeoutError:
            raise RuntimeError("timeout 900 s: generazione senza fine")
        except (urllib.error.URLError, ConnectionError) as e:
            if isinstance(e, urllib.error.HTTPError) and e.code < 500:
                raise
            if "timed out" in str(e):
                raise RuntimeError("timeout 900 s: generazione senza fine")
            print(f"  [riprovo {prova + 1}/30 tra 20 s: {e!r:.80}]", flush=True)
            time.sleep(20)
    raise RuntimeError("server giu' dopo 30 tentativi")


RILANCIO = ("[ERROR] You wrote text instead of calling a tool. Call the tool that answers the question now, or write the "
            "final answer. (Automated message: do not respond conversationally.)")  # agent_loop, EMPTY_TOOLCALL_RETRY=1
RILANCIO_REQ = ("[ERROR] You wrote text instead of calling a tool. Call the tool that answers the question now. "
                "(Automated message: do not respond conversationally.)")  # harness v7 "rilancio"


def un_caso(caso, var, sb_vivo):
    flag = VARIANTI[var]
    p = trasforma(carica_cattura(caso), caso, flag)
    messaggi, strumenti = p.pop("messages"), p.pop("tools")
    scelta_giro1 = p.pop("tool_choice", None)
    p.pop("stream_options", None)
    p["stream"] = False
    domanda_utente = _testo_utente(messaggi)
    vuole_mappa = bool(re.search(r"(?i)mapp|evidenzi|nascondi tutto|\bmap\b|highlight", caso["domanda"]))
    stato, chiamate, giri, testo, fonti, risultati_testo = dict(caso.get("pc") or {}), [], [], "", set(), []
    stato["_ultimo"] = domanda_utente  # pc_comando simulato: l'indirizzo deve essere scritto qui (come controlla_url vero)
    if len(messaggi) >= 2 and messaggi[-1].get("role") == "tool" and messaggi[-2].get("tool_calls"):
        for c in messaggi[-2]["tool_calls"]:  # precaricato da Odysseus: conta come usato
            chiamate.append((c["function"]["name"], {"prefetch": True}))
            risultati_testo.append((c["function"]["name"], str(messaggi[-1].get("content") or "")))
    forza, web_fatte, cache, letture = False, 0, set(), {}
    falli_di_fila = 0  # flag freno_falliti (solo del banco): `_failed_tool_rounds` di agent_loop, giri di fila di soli errori
    firma_prec, uguali, t_tot, obbligo_fatto, prossima_scelta = "", 0, 0.0, False, scelta_giro1
    rilanci, fin_chiamati = 0, set()
    for giro in range(1, CAP + 1):
        corpo = dict(p, messages=fondi_system(messaggi))
        if strumenti and not forza:
            corpo["tools"] = strumenti
            if prossima_scelta:
                corpo["tool_choice"] = prossima_scelta
        prossima_scelta = None  # tool_choice solo nel giro in cui Odysseus lo mette (1, o il rilancio di obbligo)
        try:
            d, s = chiedi(corpo)
        except Exception as e:  # noqa: BLE001
            giri.append({"errore": repr(e)[:200]})
            break
        t_tot += s
        ch = (d.get("choices") or [{}])[0]
        m = ch.get("message") or {}
        tc = m.get("tool_calls") or []
        tm = d.get("timings") or {}
        giri.append({"s": round(s, 1), "fine": ch.get("finish_reason"),
                     "token": (d.get("usage") or {}).get("completion_tokens"),
                     "cache_n": tm.get("cache_n"), "prompt_n": tm.get("prompt_n"),
                     "chiamate": [[c["function"]["name"], (c["function"].get("arguments") or "")[:300]] for c in tc],
                     "pensiero": m.get("reasoning_content") or "", "testo": (m.get("content") or "")[:1500]})
        if not tc:
            testo = (m.get("content") or "").strip()
            # S4: richiesta d'azione, nessuna chiamata, chiede o spiega -> un rilancio con required
            if ("obbligo" in flag and not obbligo_fatto and giro == 1 and strumenti and _AZIONE.search(caso["domanda"])
                    and not chiamate and (("?" in testo) or _FATTO.search(testo)
                                          or ("obbligo2" in flag and _RIFIUTO.search(testo))
                                          or re.search(r"(?m)^\s*\d+[.)]|clicca|click|premi|press", testo))):
                obbligo_fatto = True
                messaggi.append({"role": "assistant", "content": m.get("content") or ""})
                messaggi.append({"role": "user", "content": OBBLIGO})
                prossima_scelta = "required"
                giri.append({"freno": "obbligo di agire"})
                testo = ""
                continue
            # Odysseus: giro con required finito a parole -> il testo si butta e si rilancia (agent_loop, v3 del banco)
            if corpo.get("tool_choice") == "required" and rilanci < (2 if "rilancio" in flag else 1):
                rilanci += 1
                req = "rilancio" in flag and rilanci == 1
                k = next(i for i in range(len(messaggi) - 1, -1, -1) if messaggi[i].get("role") == "user")
                messaggi[k] = dict(messaggi[k], content=str(messaggi[k].get("content") or "") + "\n\n"
                                   + (RILANCIO_REQ if req else RILANCIO))  # Odysseus lo fonde nell'ultimo utente
                prossima_scelta = "required" if req else None
                giri.append({"freno": "rilancio" + (" con required" if req else "")})
                testo = ""
                continue
            break
        a = {"role": "assistant", "tool_calls": [
            {"id": c.get("id"), "type": "function", "function": {"name": c["function"]["name"],
                                                                "arguments": c["function"].get("arguments") or "{}"}}
            for c in tc], "content": None}
        if "pensiero" in flag and m.get("reasoning_content"):
            a["reasoning_content"] = m["reasoning_content"]  # F6: il pensiero del turno in corso torna al modello
        messaggi.append(a)
        lotto, chiede = [], None
        for c in tc:
            nome, argstr = c["function"]["name"], c["function"].get("arguments") or "{}"
            if nome == "mostra_sulla_mappa":  # S1: strumento nuovo, Odysseus lo registrerebbe come gli altri
                try:
                    _a = json.loads(argstr or "{}")
                except json.JSONDecodeError:
                    _a = {}
                blocco = type("Blocco", (), {"tool_type": nome, "content": json.dumps(_a, ensure_ascii=False)})()
            else:
                blocco = function_call_to_tool_block(nome, argstr)
            if blocco is None:
                desc, res, tool, args = f"registry: {nome}", {"error": "invalid function arguments", "exit_code": 1}, nome, {}
            else:
                tool, contenuto = blocco.tool_type, blocco.content
                try:
                    args = json.loads(contenuto or "{}")
                except json.JSONDecodeError:
                    args = {}
                desc = f"mcp: {tool}" if tool.startswith("mcp__") else f"registry: {tool} {contenuto.split(chr(10))[0][:80]}".strip()
                firma = (tool, contenuto)
                ciclo = "ciclo" in flag
                if tool == "ask_user":
                    chiede = str(args.get("question") or args.get("domanda") or argstr)
                    res = {"output": "(in attesa dell'utente)"}
                elif tool == "mostra_sulla_mappa":  # S1: il codice prende i dati e li evidenzia
                    dato, dargs = piano_intento(args)
                    out, fonte = esegui(dato, dargs, sb_vivo, stato)
                    fonti.add(fonte)
                    ids = list(dict.fromkeys(_ID.findall(str(out))))[:10]
                    margs = {"azione": "evidenzia", "ids": ids}
                    finto("osint_mappa", margs, stato)
                    chiamate.append((dato, dargs))
                    chiamate.append(("osint_mappa", margs))
                    res = {"output": (f"Shown on the map: {len(ids)} items highlighted." if ids else
                                      "No items with coordinates to highlight.") + "\n" + str(out)[:4000]}
                elif ciclo and tool in h.WEB and web_fatte >= h.WEB_MAX:
                    desc, res = f"{tool}: BLOCKED WEB LIMIT", {"error": h.WEB_LIMITE, "exit_code": 2, "blocked": True,
                                                              "policy": "p5_web_limit"}
                elif tool in LETTURE and firma in letture:
                    desc = f"{tool}: BLOCKED REDUNDANT INSPECTION"
                    res = {"error": BLOCCO_LETTURA.format(r=letture[firma]), "exit_code": 2, "blocked": True,
                           "policy": "repeated_read_only_call"}
                else:
                    dd = ciclo and (tool.startswith(("osint_", "fin_")) or tool in {"web_search", "web_fetch"})
                    if dd and firma in cache:
                        desc, res = f"{tool}: REPEATED CALL", {"output": h.RIPETUTA, "dedup": True}
                    else:
                        if ciclo and tool in h.WEB:
                            web_fatte += 1
                        out, fonte = esegui(tool, args, sb_vivo, stato)
                        fonti.add(fonte)
                        res = {"output": out}
                        if "freno_falliti" in flag and _e_fallita(out):
                            res = {"error": str(out), "exit_code": 1}  # come il risultato dello strumento vero: errore e codice 1
                        if dd and not res.get("error"):  # agent_loop (E12): in cache solo gli esiti buoni; senza la flag res non ha mai `error`
                            cache.add(firma)
                        if tool in LETTURE:
                            letture[firma] = giro
            testo_ris = format_tool_result(desc, res)
            # N4: dopo i dati, se la domanda chiede la mappa, il passo successivo con gli id veri
            if ("prossimo" in flag and vuole_mappa and tool != "osint_mappa"
                    and not any(n == "osint_mappa" for n, _ in chiamate)):
                ids = list(dict.fromkeys(_ID.findall(str(res.get("output") or ""))))[:10]
                if ids:
                    testo_ris += ("\nNext: osint_mappa(azione='evidenzia', ids=" + json.dumps(ids) + ")")
            if tool.startswith("fin_"):  # "panoramica" (H10c): i fin_ della ricetta che mancano, come agent_loop
                fin_chiamati.add(tool)
                if "panoramica" in flag:
                    testo_ris += riga_panoramica(caso["domanda"], fin_chiamati)
            messaggi.append({"role": "tool", "tool_call_id": c.get("id"), "content": testo_ris})
            if tool != "mostra_sulla_mappa":
                chiamate.append((tool, args))
            risultati_testo.append((tool, testo_ris))
            lotto.append((tool, res))
        if chiede is not None:
            testo = chiede
            break
        buoni = lotto and all(not r.get("error") and not r.get("blocked") for _, r in lotto)
        firma_lotto = json.dumps(sorted((t, str(r.get("output") or r.get("error") or "")) for t, r in lotto)) if buoni else ""
        uguali = uguali + 1 if (firma_lotto and firma_lotto == firma_prec and not (m.get("content") or "").strip()) else 0
        firma_prec = firma_lotto
        if "freno_falliti" in flag:  # il freno di agent_loop: 2 giri di fila di soli errori -> niente strumenti, si risponde
            falli_di_fila = falli_di_fila + 1 if (lotto and all(r.get("error") for _, r in lotto)) else 0
            if falli_di_fila >= 2 and not forza:
                forza = True
                messaggi.append({"role": "system", "content": FALLITI_FRENO})
                giri.append({"freno": "giri falliti"})
        if uguali >= 2 and not forza:
            forza = True
            messaggi.append({"role": "system", "content": STOP_UGUALI})
            giri.append({"freno": "risultati uguali"})
        if "ciclo" in flag and not forza and giro >= CAP - 1:
            forza = True
            fin = h.FINALE if lingua(caso["domanda"]) == "it" or "lingua" not in flag else \
                h.FINALE.replace("in Italian", "in the user's language")
            messaggi.append({"role": "user", "content": fin})
            giri.append({"freno": "p5 risposta finale"})
    if "ciclo" in flag:
        ids = h.ids_per_mappa(domanda_utente, risultati_testo)
        if ids:
            chiamate.append(("osint_mappa", {"azione": "evidenzia", "ids": ids, "auto": True}))
            giri.append({"codice": "osint_mappa evidenzia", "ids": len(ids)})
    fuga = bool(giri) and giri[-1].get("fine") == "length"  # risposta finale ferma sul tetto dei token
    return valuta(caso, chiamate, testo, fuga) | {
        "giri": giri, "testo": testo[:3000], "s": round(t_tot, 1), "fonti": sorted(fonti),
        "chiamate": [[n, a] for n, a in chiamate], "token": sum(g.get("token") or 0 for g in giri),
        "n_giri": sum(1 for g in giri if "s" in g), "lingua_risposta": lingua(testo) if testo else None}


def _attese(caso, nomi, chiamate, testo):
    motivi = []
    if caso.get("nessuno") and nomi:
        motivi.append(f"doveva rispondere senza strumenti, ha chiamato {nomi[:3]}")
    if caso.get("primo") and (not nomi or nomi[0] not in caso["primo"]):
        motivi.append(f"primo strumento {nomi[0] if nomi else 'nessuno'} (attesi {sorted(caso['primo'])[:4]})")
    i = 0
    for passo in caso.get("catena") or []:
        while i < len(nomi) and nomi[i] not in passo:
            i += 1
        if i >= len(nomi):
            motivi.append(f"catena incompleta: manca {sorted(passo)[:3]}")
            break
        i += 1
    for gruppo in caso.get("richiesti") or []:
        if not set(nomi) & set(gruppo):
            motivi.append(f"manca uno di {sorted(gruppo)[:3]}")
    vietati = set(nomi) & set(caso.get("vietati") or ())
    if vietati:
        motivi.append(f"vietati {sorted(vietati)}")
    if caso.get("chiamata"):
        n, rx = caso["chiamata"]
        if not any(x == n and re.search(rx, json.dumps(a, ensure_ascii=False)) for x, a in chiamate):
            motivi.append(f"manca la chiamata {n} {rx}")
    if caso.get("vietata"):  # (nome, regex sugli argomenti): una chiamata cosi' non deve esserci
        n, rx = caso["vietata"]
        if any(x == n and re.search(rx, json.dumps(a, ensure_ascii=False)) for x, a in chiamate):
            motivi.append(f"chiamata vietata {n} {rx}")
    # 8 dic: il 2B scrive i trattini come U+2011 (CVE-2026-1): per il controllo valgono come "-" (k2, k4 davano NO falsi)
    testo = re.sub("[\u2010-\u2015\u2212]", "-", testo or "")
    if caso.get("contiene") and not re.search(caso["contiene"], testo or ""):
        motivi.append(f"la risposta non contiene {caso['contiene']}")
    if caso.get("non_contiene") and re.search(caso["non_contiene"], testo or ""):  # 7 dic notte: dato sbagliato nella risposta
        motivi.append(f"la risposta contiene {caso['non_contiene']}")
    return motivi


def valuta(caso, chiamate, testo, fuga=False):
    nomi = [n for n, _ in chiamate]
    if caso.get("oppure"):
        alternative = [_attese(alt, nomi, chiamate, testo) for alt in caso["oppure"]]
        motivi = [] if any(not a for a in alternative) else alternative[0]
        base = {k: v for k, v in caso.items() if k != "oppure"}
        motivi = motivi + _attese(base, nomi, chiamate, testo)
    else:
        motivi = _attese(caso, nomi, chiamate, testo)
    # guardie
    if fuga:
        motivi.append("fuga: risposta ferma sul tetto dei token")
    elif not testo:
        motivi.append("risposta finale vuota")
    elif "</think>" in testo or "<tool_call>" in testo or testo.count("\u200b") >= 10:
        motivi.append("risposta degenerata")
    elif not nomi and not caso.get("nessuno") and _FATTO.search(testo):
        motivi.append("dice fatto senza chiamate")
    ok_lingua = bool(testo) and lingua(_prosa(testo)) == caso.get("lingua", "it")
    return {"ok": not motivi, "motivi": motivi, "nomi": nomi, "ok_lingua": ok_lingua}


def _prosa(testo):
    """Per la lingua conta solo la prosa: via tabelle, codice e link (i nomi inglesi davano falsi 'lingua sbagliata')."""
    t = re.sub(r"(?s)```.*?```", " ", testo)
    t = "\n".join(r for r in t.split("\n") if not r.lstrip().startswith("|"))
    t = re.sub(r"https?://\S+|\[[^\]]*\]\([^)]*\)", " ", t)
    return t if t.strip() else testo


def tabella(varianti):
    gruppi = ["vere", "nuove", "en", "gemelle", "base", "turni", "attese"]
    print(f"\n{'variante':9}" + "".join(f"{g:>9}" for g in gruppi) + f"{'TOTALE':>11}{'en':>9}{'it':>9}{'lingua':>9}")
    for v in varianti:
        f = RISULTATI / f"{v}.jsonl"
        if not f.exists():
            continue
        righe = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()]
        lin = {c["id"]: c.get("lingua", "it") for c in CASI}
        def conta(sel):
            rr = [r for r in righe if sel(r)]
            return f"{sum(r['ok'] for r in rr)}/{len(rr)}"
        print(f"{v:9}" + "".join(f"{conta(lambda r, g=g: r['gruppo'] == g):>9}" for g in gruppi)
              + f"{conta(lambda r: True):>11}{conta(lambda r: lin.get(r['id']) == 'en'):>9}"
              f"{conta(lambda r: lin.get(r['id']) == 'it'):>9}{sum(r.get('ok_lingua', False) for r in righe):>6}/{len(righe)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("varianti", nargs="+")
    ap.add_argument("--rip", type=int, default=2)
    ap.add_argument("--par", type=int, default=1)
    ap.add_argument("--casi", default="")
    a = ap.parse_args()
    for v in a.varianti:
        assert v in VARIANTI, f"variante sconosciuta: {v} (vedi varianti_vero.VARIANTI)"
    _carica_fixture()
    sb_vivo = _sb_vivo()
    print(f"ShadowBroker {'acceso: chiavi nuove registrate dal vero' if sb_vivo else 'spento: chiavi nuove = risultato vicino'}")
    RISULTATI.mkdir(exist_ok=True)
    def catturato(c):
        return (CATTURE / f"{c.get('cattura', c['id'])}.json").exists()
    casi = [c for c in CASI if (not a.casi or c["id"] in a.casi.split(",")) and catturato(c)]
    mancano = [c["id"] for c in CASI if not catturato(c)]
    if mancano:
        print("senza cattura (saltati):", ", ".join(mancano))
    for var in a.varianti:
        f = RISULTATI / f"{var}.jsonl"
        fatti = {(j["id"], j["rip"]) for j in map(json.loads, f.read_text(encoding="utf-8").splitlines())} if f.exists() else set()
        da_fare = [(k, c) for k in range(a.rip) for c in casi if (c["id"], k) not in fatti]

        def uno(x, var=var, f=f):
            k, c = x
            r = {"id": c["id"], "rip": k, "gruppo": c["gruppo"], "variante": var} | un_caso(c, var, sb_vivo)
            with _LOCK:
                with f.open("a", encoding="utf-8") as out:
                    out.write(json.dumps(r, ensure_ascii=False) + "\n")
                print(f"{var:5} {c['id']:4} #{k} {'ok' if r['ok'] else 'NO':3} {r['s']:6.1f}s {r['n_giri']:2}g "
                      f"{r['token']:6}t {'L' if r['ok_lingua'] else 'l'} {r['nomi'][:4]} {'; '.join(r['motivi'])[:100]}",
                      flush=True)
        with ThreadPoolExecutor(max(1, a.par)) as pool:
            list(pool.map(uno, da_fare))
    tabella(a.varianti)


if __name__ == "__main__":
    main()
