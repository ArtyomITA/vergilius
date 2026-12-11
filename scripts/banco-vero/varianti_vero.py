"""Varianti del banco vero, v2 del 6 dic 2026 (revisione di Fable: ricerche/harness-lfm/06-revisione-fable.md).

Ogni variante = insieme di interruttori; ogni interruttore trasforma il payload catturato (V0, VERGILIUS_HARNESS=off)
o accende un comportamento del loop. Nomi come nella revisione:
  fresco     F1 prodotto: tool_choice=required solo se la domanda chiede davvero un dato (non per saluti con "today")
  tetto      F1 prodotto: max_tokens 4096 per giro (niente fughe da 32768)
  lingua     F2: via "answer in Italian", risposta nella lingua dell'utente + riga calcolata dal codice
  pulisci    F3: via direttiva map/navigation, local-machine mode, blocchi UNTRUSTED (skill, memorie) e turni U+2063,
             righe che nominano strumenti non offerti
  strumenti  F4: + osint_situazione e osint_allerte, - media e file (inspect_media, glob, python...)
  descrizioni F5: description ritoccate (App, Clipboard, manage_memory, osint_*, fin_mercati), valori in inglese
  ricette    S5: ricette P5 scelte dal lessico ACCANTO alla domanda (system invariato, nessuno strumento tolto)
  pensiero   F6: il pensiero dei giri con strumenti del turno in corso torna al modello
  obbligo    S4: se al giro 1 chiede o spiega invece di agire su una richiesta d'azione, un rilancio con required
  prossimo   N4: dopo i dati, se la domanda chiede la mappa, il risultato finisce con "Next: osint_mappa(...ids...)"
  appunti    regola P5: domanda con appunti/clipboard senza ricorda/memoria -> manage_memory tolta
  intenti    S1: strumento d'intento mostra_sulla_mappa(cosa, dove): il codice prende i dati e li evidenzia
  ciclo      +f +g +c di P5 (risposta finale forzata, ripetute, web max 2, mappa dal codice)
  p5 / filtro  regole di P5 nel system / filtro strumenti a lessico (varianti di ieri)
"""
import copy
import json
import os
import re
import threading

from src import harness_p5 as h
from src.harness_v7 import (_DESC_PREPEND3, _METEO, _NAVIGA, _NOME_ARTICOLO, _NOME_CAMERE, _NOME_PERCORSO, _NOMI_RECON,
                            _OGGI, _RICORDA, _SCRIVI, CONFINE, MAPPA2_RICETTA, MAPPA2_SISTEMA, METEO_FUORI_TEMA,
                            RICETTA_ARTICOLO, RICETTA_CAMERE, RICETTA_CAMERE2, RICETTA_MEMORIA, RICETTA_PERCORSO, RICETTA_RECON,
                            RICETTA_SCRIVI, app_aperta_prima, con_bus_mappa, data_italiana, ricette_4b, schema_meteo,
                            schemi_4b, schemi_articolo, schemi_instrada2, schemi_percorso, schemi_recon, schemi_telecamere, togli_frasi_browser,
                            vista_inquadra, vista_toglie_pc, vuole_solo_articolo, vuole_solo_vista)
from src.shadowbroker import schemi as _schemi

_H1 = {"fresco", "tetto", "lingua", "pulisci"}
_H2 = _H1 | {"strumenti", "descrizioni"}
_H3 = _H2 | {"ricette"}
VARIANTI = {
    "V0": set(), "H0a": set(), "H0b": set(),          # riferimento, due copie = prova A/A
    "V0L": {"ciclo"}, "P5": {"p5", "filtro", "ciclo"}, "P6": {"p5", "ciclo"},
    "H1": _H1, "H2": _H2, "H2b": _H2, "H3": _H3,   # H2b = copia di H2: prova A/A
    "H3r": _H3 | {"pensiero"},
    "H4": _H3 | {"obbligo", "prossimo"},
    "H5": _H3 | {"intenti"},          # S1: strumento d'intento mostra_sulla_mappa eseguito dal codice
    "H6": _H2 | {"intenti", "obbligo", "prossimo", "appunti"},   # H2 + cure strutturali (6 dic, dopo H2)
    "H4c": _H3 | {"obbligo", "prossimo", "ciclo"},
    # H7 (dopo H6): obbligo anche su rifiuti e "terro' a mente", description di App (scrivere subito) e di fin_insider
    # (MSPR), ciclo +f +g +c. H7b = copia (prova A/A sulla candidata finale).
    "H7": _H2 | {"intenti", "obbligo", "prossimo", "appunti", "obbligo2", "descrizioni2", "ciclo"},
    "H7b": _H2 | {"intenti", "obbligo", "prossimo", "appunti", "obbligo2", "descrizioni2", "ciclo"},
    # H8 (dopo H3, 92% a meta'): H7 + ricette accanto alla domanda. H8b = copia (prova A/A sulla candidata finale).
    "H8": _H3 | {"intenti", "obbligo", "prossimo", "appunti", "obbligo2", "descrizioni2", "ciclo"},
    "H8b": _H3 | {"intenti", "obbligo", "prossimo", "appunti", "obbligo2", "descrizioni2", "ciclo"},
    # H9: H8 con tetto 8192 invece di 4096 (H3 aveva 5 risposte tagliate dal tetto)
    "H9": (_H3 - {"tetto"}) | {"tetto8k", "intenti", "obbligo", "prossimo", "appunti", "obbligo2", "descrizioni2",
                               "ciclo"},
}
# 6 dic pomeriggio, banco v3 (rilancio di Odysseus simulato, domande a piu' turni, lingua senza tabelle):
# H9n = H9 rimisurata sul banco v3; H10 = H9 + i difetti visti dal vivo (giorno in italiano, browser_open, rilancio)
VARIANTI["H9n"] = set(VARIANTI["H9"])
VARIANTI["H10"] = VARIANTI["H9"] | {"giorno", "descrizioni3", "rilancio"}
# H10b: H10 con la data italiana nel blocco di contesto (con "giorno" accanto alla domanda n6 la leggeva come dell'utente)
VARIANTI["H10b"] = VARIANTI["H9"] | {"giorno2", "descrizioni3", "rilancio"}
# H10c: H10b + "panoramica" (scatta solo sulle domande di panoramica finanziaria: nel banco solo m1)
VARIANTI["H10c"] = VARIANTI["H10b"] | {"panoramica"}
# H10d: H10c + "browser" (browser_* solo se la domanda chiede di aprire/visitare/navigare: n1, t1, m5 aprivano i link)
VARIANTI["H10d"] = VARIANTI["H10c"] | {"browser"}
# 6 dic sera: H11a = H10d + "confine" (etichetta "User's message: ": t6 leggeva la frase come parte del contesto);
# H11b = H11a + "memoria" (riga manage_memory per "ricordati che / remember that")
VARIANTI["H11a"] = VARIANTI["H10d"] | {"confine"}
VARIANTI["H11b"] = VARIANTI["H11a"] | {"memoria"}
# H11c = H11b + "scrivi" (app aperta in un turno prima + "scrivici 'X'": m7 leggeva solo 'X'). Cambia solo m7.
VARIANTI["H11c"] = VARIANTI["H11b"] | {"scrivi"}
# 6 dic sera, attese vecchie di prova_modello_finanza (gruppo "attese": w1-w5 meteo, h1-h5 "mostra solo X"):
# H12a = H11c + meteo (get_weather sempre nella lista), H12b = H11c + meteo2 (solo sul meteo), H12c = H11c + mappa2
VARIANTI["H12a"] = VARIANTI["H11c"] | {"meteo"}
VARIANTI["H12b"] = VARIANTI["H11c"] | {"meteo2"}
VARIANTI["H12c"] = VARIANTI["H11c"] | {"mappa2"}
# fase A (7 dic 00:13): meteo 20/20 con get_weather (H12a = H12b), mappa2 = livelli per navi e aerei, contratti sempre
# evidenzia. H12d = le due migliori insieme (meteo2 tocca la lista solo sulle domande di meteo), per la fase B
VARIANTI["H12d"] = VARIANTI["H11c"] | {"meteo2", "mappa2"}
# 7 dic notte (T7): H13a = H12b + "recon" (osint_recon / osint_cyber in lista solo sulle domande di sanzioni, IP, CVE, C2)
VARIANTI["H13a"] = VARIANTI["H12b"] | {"recon"}
# 7 dic notte (T8): H13b = H13a + "telecamere" (osint_telecamere in lista solo sulle domande di telecamere pubbliche)
VARIANTI["H13b"] = VARIANTI["H13a"] | {"telecamere"}
# 7 dic notte (T9, T10): H13c = H13b + "articolo" (osint_articolo sulle domande "apri la notizia") + "percorso" (osint_percorso
# sulle domande di strada fra due luoghi)
VARIANTI["H13c"] = VARIANTI["H13b"] | {"articolo", "percorso"}
# 7 dic notte (fase 4b): H13d = H13c + i sette strumenti OSINT scritti ma fuori lista (cerca, sorveglianza, storico, rischio,
# radio, satellite, sar), ognuno solo sulle domande che lo chiamano, al massimo due per domanda
VARIANTI["H13d"] = VARIANTI["H13c"] | {"cerca", "sorveglianza", "storico", "rischio", "radio", "satellite", "sar"}
# 7 dic (T21, dai due errori di H13d): H13e = H13d + "browser2" (senza browser_* in lista il system prompt non li
# insegna piu': ra5 cercava browser_open e ripiegava su App+Click) + "storico2" (ricetta: il passato e' osint_storico,
# non i feed di adesso: st1)
VARIANTI["H13e"] = VARIANTI["H13d"] | {"browser2", "storico2", "articolo2", "camere2"}  # articolo2: o1/o2 dal vivo (browser_open)
# 7 dic notte (bus della mappa di ShadowBroker): H13f = H13e + "vista" (osint_vista sulle domande che parlano di cio' che
# l'utente ha sulla mappa; con lui in lista osint_mappa dichiara anche raggio_km, bounds, seleziona, deseleziona)
VARIANTI["H13f"] = VARIANTI["H13e"] | {"vista"}
# 8 dic (T30, S1 di FABLE-VERIFICA): H13f_i2 = H13f + "instrada2" (classificatore di famiglie dopo le regex di coda)
VARIANTI["H13f_i2"] = VARIANTI["H13f"] | {"instrada2"}


# 10 dic: VIVA = la catena viva (i flag della riga VERGILIUS_HARNESS_V7 di vergilius.env, oltre i 40 di H13f_i2: radio3/4,
# rete_*, sar3, zona2...). VIVA+mappa2 / VIVA-rete_intorno aggiungono / tolgono un flag. Il payload non passa da trasforma()
# (non conosce quei flag) ma da harness_v7.trasforma, come verifica_v7.py; "_viva" e' solo il marcatore.
_ENV_VIVO = "D:/assistenteeee/vergilius.env"
_LOCK_VIVA = threading.Lock()


def flag_viva(nome: str) -> set:
    riga = next(r for r in open(_ENV_VIVO, encoding="utf-8") if r.startswith("VERGILIUS_HARNESS_V7="))
    fl = {x.strip() for x in riga.split("=", 1)[1].split(",") if x.strip()}
    for segno, f in re.findall(r"([+-])(\w+)", nome[4:]):
        fl = fl | {f} if segno == "+" else fl - {f}
    return fl | {"_viva"}


class _Varianti(dict):
    def __contains__(self, k):
        return dict.__contains__(self, k) or str(k).startswith("VIVA")

    def __missing__(self, k):
        if str(k).startswith("VIVA"):
            return flag_viva(k)
        raise KeyError(k)


VARIANTI = _Varianti(VARIANTI)


def trasforma_viva(p: dict, caso: dict, flag: set) -> dict:
    """Payload catturato (V0) -> quello che fa harness_v7 con i flag vivi (lista fissa se 'strumenti', poi trasforma)."""
    from src import harness_v7 as v7
    fl = set(flag) - {"_viva"}
    q = copy.deepcopy(p)
    with _LOCK_VIVA:  # strumenti_fissi legge i flag dall'ambiente
        os.environ["VERGILIUS_HARNESS"] = "v7"
        os.environ["VERGILIUS_HARNESS_V7"] = ",".join(sorted(fl))
        if "strumenti" in fl:
            # 11 dic: con "prefisso"/"lista_congelata" la lista dipende dalla storia (come in agent_loop, che passa i messaggi)
            q["tools"] = v7.strumenti_fissi(domanda=caso["domanda"], messaggi=q["messages"] if {"prefisso", "lista_congelata"} & fl else None)
        return v7.trasforma(q, v7.domanda_del_turno(q["messages"]), fl)
_DESC_PREPEND2 = {  # H7, interruttore "descrizioni2" (si somma a "descrizioni")
    "mcp__windows__App": "After launching, to write text in the app call mcp__windows__Type(text=...) right away: the "
                         "new window already has focus, no need to look at the screen first. ",
    "fin_insider": "MSPR = Monthly Share Purchase Ratio, the insider-sentiment score from -100 to +100 ('cos'e' "
                   "l'MSPR', 'what does MSPR mean'): ALWAYS answer it with this tool, never from the web or memory. ",
}

# ── lingua ─────────────────────────────────────────────────────────────────────
_IT = re.compile(r"(?i)\b(il|lo|la|le|gli|che|di|del|della|dei|per|non|sono|cosa|come|sulla|sul|negli|nel|questo|"
                 r"questi|ciao|grazie|oggi|apri|aprimi|mostrami|metti|chi|qual|quanto|quanti|ricordati|segnami|"
                 r"adesso|tutto|sta|stai|e'|è|anche|ultimi|giorni|mondo|schermo|appunti|scrivi)\b")
_EN = re.compile(r"(?i)\b(the|what|who|which|how|is|are|on|in|of|to|and|my|me|you|your|today|now|right|show|open|"
                 r"put|remember|that|does|mean|any|over|have|done|last|few|days|much|spend|total|write|hi|good|"
                 r"morning|help|with|can|latest|moved|ones|runs|since|when)\b")


def lingua(testo: str) -> str:
    t = str(testo or "")
    return "it" if len(_IT.findall(t)) >= len(_EN.findall(t)) else "en"


# ── F1 prodotto ────────────────────────────────────────────────────────────────
_DATO = re.compile(r"(?i)notizi|news|prezz|price|quot|bors|stock|share|market|mercat|titol|contratt|contract|appalt|"
                   r"allert|alert|allarm|meteo|weather|guerra|war\b|bellic|militar|aere|aircraft|flight|vol[io]\b|"
                   r"nav[ei]\b|ship|succed|happening|going on|situazion|insider|mspr|ceo|guida|runs\b|chi e'|who('s| is)|"
                   r"finanz|financ|econom|quadro|overview|panoram")  # 6 dic: e2e "quadro generale... info finanziarie"

# ── F5 description ─────────────────────────────────────────────────────────────
_DESC_PREPEND = {
    "mcp__windows__App": "Open, start or switch to an app NOW when the user asks ('open X', 'apri X', 'aprimi X'): "
                         "mode='launch', name='X'. Do it; do not explain the steps. ",
    "mcp__windows__Clipboard": "Windows clipboard ('appunti' in Italian). 'put X in the clipboard' / 'metti negli "
                               "appunti X' / 'copia X' -> mode='set', text='X'. ",
    "manage_memory": "Long-term facts about the user ('remember that...', 'ricordati che...'). NOT the clipboard: "
                     "'appunti' = clipboard. ",
    "osint_notizie": "Call with NO arguments for the top world events right now (wars, attacks, strikes, bombings). ",
    "osint_situazione": "What is happening in the world right now: wars, attacks, strikes, bombings, crises "
                        "('what's going on', 'cosa succede'). ",
    "osint_allerte": "Alerts right now ('alerts', 'allerte', 'allarmi'), also for one country or region. ",
    "fin_mercati": "Stock prices and markets ('defense stocks', 'titoli della difesa' = shares, not news headlines). ",
}
_DESC_VIA = {
    "mcp__windows__App": "If launching an application is known to take focus or disrupt the user, obtain permission "
                         "first, reusing existing authorization.",
    "mcp__windows__Clipboard": "Avoid using it merely to pass data between tools and coordinate known interference "
                               "with the user.",
}
_MEDIA_FILE = {"inspect_media", "transcribe_media", "extract_text", "pdf_extract", "glob", "grep", "ls", "python",
               "read_file"}
# Nomi di strumenti di Odysseus che compaiono nel testo del prompt (righe da togliere se non offerti)
_FANTASMI = {"get_workspace", "list_cookbook_servers", "manage_calendar", "manage_tasks", "manage_skills",
             "private_browser", "web_search", "web_fetch", "trigger_research", "youtube_tool", "host_shell", "bash",
             "browser_more", "osint_situazione", "osint_allerte", "osint_cerca", "osint_recon", "osint_rischio",
             "osint_storico"} | _MEDIA_FILE


def _nome(t):
    return (t.get("function") or {}).get("name") or t.get("name") or ""


def carica_cattura(caso):
    """Payload catturato del caso (V0). Con 'storia' (domande a piu' turni) il turno prima, come Odysseus lo rimanda,
    va dopo il blocco delle memorie e prima del turno in corso; 'cattura' = usa la cattura di un altro caso."""
    from pathlib import Path
    qui = Path(__file__).parent
    p = json.loads((qui / "catture" / f"{caso.get('cattura', caso['id'])}.json").read_text(encoding="utf-8"))
    p.pop("_banco", None)
    if caso.get("cattura") and caso["cattura"] != caso["id"]:  # cattura di un altro caso: al suo posto la domanda di questo
        from casi import CASI
        vecchia = next((c["domanda"] for c in CASI if c["id"] == caso["cattura"]), None)
        if vecchia and vecchia != caso["domanda"]:
            for x in reversed(p["messages"]):
                if x.get("role") == "user" and isinstance(x.get("content"), str) and vecchia in x["content"]:
                    x["content"] = x["content"].replace(vecchia, caso["domanda"])
                    break
    if caso.get("storia"):
        m = p["messages"]
        i = 1  # dopo i blocchi UNTRUSTED (skill, memorie), ognuno seguito dal turno U+2063
        while len(m) > i + 2 and str(m[i].get("content") or "").startswith("UNTRUSTED SOURCE DATA"):
            i += 2
        m[i:i] = json.loads((qui / "storie" / f"{caso['storia']}.json").read_text(encoding="utf-8"))
    return p


_CANONICO = None
_MAI_FISSI = {"mcp__windows__PowerShell",  # entra solo in alcune catture, pericoloso, non serve qui
              "mcp__windows__FileSystem"}  # file (F4: niente file); entra solo con la cattura m1 del 6 dic pom.


def _canonico():
    """Unione degli strumenti di tutte le catture (chip Intelligence+Financial+Vista+Computer+Browser), nell'ordine
    in cui compaiono, senza media e file, + osint_situazione e osint_allerte. Prima versione della lista fissa."""
    global _CANONICO
    if _CANONICO is None:
        from pathlib import Path
        visti, lista = set(), []
        for f in sorted((Path(__file__).parent / "catture").glob("*.json")):
            for t in json.loads(f.read_text(encoding="utf-8")).get("tools") or []:
                n = _nome(t)
                if n and n not in visti and n not in _MEDIA_FILE and n not in _MAI_FISSI:
                    visti.add(n)
                    lista.append(t)
        osint = {t["function"]["name"]: t for t in _schemi.OSINT_TOOL_SCHEMAS}
        for n in ("osint_situazione", "osint_allerte"):
            if n not in visti and n in osint:
                lista.append(osint[n])
        _CANONICO = lista
    return _CANONICO


def _togli_righe_fantasma(testo: str, offerti: set) -> str:
    fuori = []
    for riga in testo.split("\n"):
        nominati = {n for n in _FANTASMI if re.search(rf"(?<![\w]){re.escape(n)}(?![\w])", riga)}
        if nominati - offerti:
            continue
        fuori.append(riga)
    return "\n".join(fuori)


def _togli_sezione(testo: str, titolo: str) -> str:
    i = testo.find(titolo)
    if i < 0:
        return testo
    righe = testo[i:].split("\n")
    j = 1
    while j < len(righe) and (righe[j].startswith("- ") or righe[j].startswith("  ")):
        j += 1
    return (testo[:i].rstrip("\n") + "\n" + "\n".join(righe[j:])).rstrip() + "\n"


def _ultimo_utente(messaggi):
    for k in range(len(messaggi) - 1, -1, -1):
        if messaggi[k].get("role") == "user":
            return k
    return None


def _prima_della_domanda(messaggi, domanda, aggiunta):
    k = _ultimo_utente(messaggi)
    if k is None:
        return
    c = str(messaggi[k].get("content") or "")
    i = c.rfind(domanda)
    messaggi[k]["content"] = (c[:i] + aggiunta + c[i:]) if i >= 0 else (c + "\n\n" + aggiunta)


def trasforma(p: dict, caso: dict, flag: set) -> dict:
    """Payload catturato (V0) -> payload della variante, come lo costruirebbe Odysseus con quell'harness."""
    if "_viva" in flag:
        return trasforma_viva(p, caso, flag)
    p = copy.deepcopy(p)
    dom = caso["domanda"]
    m = p["messages"]
    if "p5" in flag:  # regole P5 al posto delle regole di profilo (come deriva_p5)
        s = m[0]["content"]
        for reg, fin in ((_schemi.REGOLE_FINANCE_LIBERE, True), (_schemi.REGOLE_OSINT_LIBERE, False),
                         (_schemi.REGOLE_FINANCE, True), (_schemi.REGOLE_OSINT, False)):
            if reg in s:
                m[0]["content"] = s.replace(reg, h.regole(dom, fin), 1)
                break
    if "filtro" in flag:
        p["tools"] = h.filtra_schemi(p["tools"], next(str(x.get("content")) for x in reversed(m) if x["role"] == "user"))
    if "fresco" in flag and p.get("tool_choice") == "required" and not _DATO.search(dom):
        p.pop("tool_choice", None)
    if "tetto" in flag:
        p["max_tokens"] = 4096
    if "tetto8k" in flag:
        p["max_tokens"] = 8192
    if "strumenti" in flag:
        # F4: lista FISSA per la combinazione di chip (uguale per ogni domanda: prefisso stabile, e niente router che
        # lascia il modello col solo ask_user come in i4), senza media e file, + osint_situazione e osint_allerte.
        p["tools"] = copy.deepcopy(_canonico())
        if "meteo" in flag:  # H12a, come harness_v7.strumenti_fissi (prima dell'intento mappa)
            p["tools"].append(schema_meteo())
        if "recon" in flag:  # H13a, come harness_v7.strumenti_fissi: dopo meteo, prima dell'intento mappa
            p["tools"] += schemi_recon(dom)
        if "telecamere" in flag:  # H13b, come harness_v7.strumenti_fissi: dopo recon, prima dell'intento mappa
            p["tools"] += schemi_telecamere(dom)
        if "articolo" in flag:  # H13c, come harness_v7.strumenti_fissi: dopo le telecamere
            p["tools"] += schemi_articolo(dom)
        if "percorso" in flag:  # H13c, come harness_v7.strumenti_fissi
            p["tools"] += schemi_percorso(dom)
        p["tools"] += schemi_4b(dom, flag)  # H13d, come harness_v7.strumenti_fissi: per flag, al massimo due
        if "instrada2" in flag:  # T30, come harness_v7.strumenti_fissi: dopo le regex, al massimo 2 famiglie dal classificatore
            p["tools"] += schemi_instrada2(dom, flag, {_nome(t) for t in p["tools"]})
        p["tools"] = con_bus_mappa(p["tools"])  # H13f, come harness_v7.strumenti_fissi: con osint_vista, osint_mappa col bus
    if "descrizioni" in flag:
        for t in p["tools"]:
            f = t.get("function") or {}
            n, d = f.get("name"), f.get("description") or ""
            if n in _DESC_VIA:
                d = d.replace(_DESC_VIA[n], "").replace("  ", " ")
            if n in _DESC_PREPEND:
                d = _DESC_PREPEND[n] + d
            if n and n.startswith(("osint_", "fin_")):
                d = d.rstrip() + " Argument values in English unless a proper name."
            if "descrizioni2" in flag and n in _DESC_PREPEND2:
                d = _DESC_PREPEND2[n] + d
            if "descrizioni3" in flag and n in _DESC_PREPEND3:
                d = _DESC_PREPEND3[n] + d
            f["description"] = d
    if "browser" in flag and (not _NAVIGA.search(dom) or vuole_solo_articolo(dom, flag) or vuole_solo_vista(dom, flag)):  # H10d (+articolo2 H13e, +vista H13f), come harness_v7
        p["tools"] = [t for t in p["tools"] if not _nome(t).startswith("browser_")]
    if vista_toglie_pc(dom, flag):  # H13f, come harness_v7: domanda sulla mappa senza parole di PC
        p["tools"] = [t for t in p["tools"] if not _nome(t).startswith(("vista_", "mcp__windows__"))]
    if "pulisci" in flag:
        s = m[0]["content"]
        if s.startswith("The user is asking for map/navigation"):
            s = s.split("\n\n", 1)[1] if "\n\n" in s else s
        s = _togli_sezione(s, "## Odysseus local-machine mode")
        offerti = {_nome(t) for t in p["tools"]}
        s = _togli_righe_fantasma(s, offerti)
        m[0]["content"] = togli_frasi_browser(s, offerti) if "browser2" in flag else s  # H13e, come harness_v7
        nuovi = [m[0]]
        salta_invisibile = False
        for x in m[1:]:
            c = str(x.get("content") or "")
            if x["role"] == "user" and c.startswith("UNTRUSTED SOURCE DATA"):
                salta_invisibile = True
                continue
            if x["role"] == "assistant" and salta_invisibile and c.strip("⁣ \n") == "" and not x.get("tool_calls"):
                salta_invisibile = False
                continue
            salta_invisibile = False
            nuovi.append(x)
        k = _ultimo_utente(nuovi)
        if k is not None:
            testa = _togli_righe_fantasma(str(nuovi[k]["content"]), offerti)
            nuovi[k]["content"] = togli_frasi_browser(testa, offerti) if "browser2" in flag else testa
        p["messages"] = m = nuovi
    if "lingua" in flag:
        s = m[0]["content"]
        s = s.replace("Answer in Italian (these notes are in English, replies are not).",
                      "Reply in the language of the user's last message (these notes are in English).")
        s = s.replace("CRITICAL: answer in Italian. Rules in English.", "CRITICAL: reply in the user's language. "
                                                                       "Rules in English.")
        s = re.sub(r"(?i)\b(answer|reply) in Italian\b", r"\1 in the user's language", s)
        m[0]["content"] = s
        nome_lingua = "English" if lingua(dom) == "en" else "Italian"
        k = _ultimo_utente(m)
        oggi = data_italiana(m[k]["content"]) if "giorno" in flag and nome_lingua == "Italian" and k is not None else ""
        _prima_della_domanda(m, dom, f"Reply language: {nome_lingua}." + (f" Oggi è {oggi}." if oggi else "") + "\n\n")
    if "giorno2" in flag and lingua(dom) == "it":  # data italiana nel blocco di contesto (H10b), come harness_v7
        k = _ultimo_utente(m)
        c = str(m[k]["content"]) if k is not None else ""
        t = _OGGI.search(c) if "; in Italian: " not in c else None
        if t:
            m[k]["content"] = c[:t.end() - 1] + f"; in Italian: {data_italiana(c)})" + c[t.end():]
    if "intenti" in flag and not vista_inquadra(dom, flag):  # H13f: inquadrare con un raggio e' osint_mappa, come harness_v7
        p["tools"] = p["tools"] + [copy.deepcopy(INTENTO_MAPPA)]
    if "appunti" in flag and re.search(r"(?i)appunti|clipboard", dom) and not re.search(r"(?i)ricord|remember|memoria|memory", dom):
        p["tools"] = [t for t in p["tools"] if _nome(t) != "manage_memory"]
    if "meteo" in flag or "meteo2" in flag:  # H12a/H12b, come harness_v7
        m[0]["content"] = str(m[0]["content"]).replace(*METEO_FUORI_TEMA)
    if "meteo2" in flag and _METEO.search(dom) and not any(_nome(t) == "get_weather" for t in p["tools"]):
        p["tools"] = p["tools"] + [schema_meteo()]
    if "mappa2" in flag:  # H12c, come harness_v7
        m[0]["content"] = str(m[0]["content"]).replace(*MAPPA2_SISTEMA)
    if "ricette" in flag:
        righe = [h.RICETTE[d] for d in h.domini(dom) if d in h.RICETTE]
        if "mappa2" in flag:
            righe = [r.replace(*MAPPA2_RICETTA) for r in righe]
        if "memoria" in flag and _RICORDA.search(dom):  # H11b, come harness_v7
            righe.append(RICETTA_MEMORIA)
        k = _ultimo_utente(m)
        if "scrivi" in flag and k is not None and _SCRIVI.search(dom) and app_aperta_prima(m, k):  # H11c
            righe.append(RICETTA_SCRIVI)
        if "recon" in flag and any(_nome(t) in _NOMI_RECON for t in p["tools"]):  # H13a, come harness_v7
            righe.append(RICETTA_RECON)
        if "telecamere" in flag and any(_nome(t) == _NOME_CAMERE for t in p["tools"]):  # H13b, come harness_v7
            righe.append(RICETTA_CAMERE2 if "camere2" in flag else RICETTA_CAMERE)
        if "articolo" in flag and any(_nome(t) == _NOME_ARTICOLO for t in p["tools"]):  # H13c, come harness_v7
            righe.append(RICETTA_ARTICOLO)
        if "percorso" in flag and any(_nome(t) == _NOME_PERCORSO for t in p["tools"]):  # H13c, come harness_v7
            righe.append(RICETTA_PERCORSO)
        righe += ricette_4b({_nome(t) for t in p["tools"]}, flag)  # H13d, come harness_v7
        if righe:
            _prima_della_domanda(m, dom, "Hints for this request:\n" + "\n".join(righe) + "\n\n")
    if "confine" in flag:  # H11a, come harness_v7: per ultimo, attaccata alla frase dell'utente
        _prima_della_domanda(m, dom, CONFINE)
    return p


# ── S1: strumenti d'intento ──────────────────────────────────────────────────────
INTENTO_MAPPA = {"type": "function", "function": {
    "name": "mostra_sulla_mappa",
    "description": ("Show things on the map the user is watching, in ONE step: the code fetches the live data and "
                    "highlights it. Use for 'show me on the map X', 'mostrami sulla mappa X', 'segnami sulla mappa X', "
                    "'evidenzia X', 'luoghi bombardati'. cosa: conflict_events (wars, attacks, strikes, bombings), "
                    "alerts (allerte, allarmi), military_flights (aerei e voli militari), ships (navi), "
                    "defense_contracts (commesse, appalti, Pentagon contracts), news (notizie). dove: optional place or "
                    "region, in English."),
    "parameters": {"type": "object", "properties": {
        "cosa": {"type": "string", "enum": ["conflict_events", "alerts", "military_flights", "ships",
                                            "defense_contracts", "news"]},
        "dove": {"type": "string", "description": "Optional place or region in English, e.g. 'Israel', 'Black Sea'."}},
        "required": ["cosa"]}}}


def piano_intento(args: dict):
    """mostra_sulla_mappa -> (strumento dei dati, argomenti)."""
    cosa, dove = str(args.get("cosa") or ""), str(args.get("dove") or "").strip()
    if cosa == "alerts":
        return "osint_allerte", ({"luogo": dove} if dove else {})
    if cosa == "military_flights":
        return "osint_militare", ({"luogo": dove} if dove else {})
    if cosa == "ships":
        return "osint_zona", {"luogo": dove or "Mediterranean Sea"}
    if cosa == "defense_contracts":
        return "fin_appalti", {}
    if cosa == "news":
        return "osint_notizie", ({"luogo": dove} if dove else {})
    return ("osint_notizie", {"luogo": dove, "tema": "war"}) if dove else ("osint_situazione", {})
