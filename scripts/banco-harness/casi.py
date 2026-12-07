"""Casi del banco harness (1 dic 2026). Ogni caso:
  domanda      testo dell'utente (italiano, come lo scrive Adrian)
  primo        strumenti accettati come PRIMA chiamata utile (richiedi_strumenti esclusa); vuoto = non conta
  sequenza     lista di insiemi: ogni insieme va soddisfatto da una chiamata, in quest'ordine (catene)
  vietati      strumenti che non devono comparire
  tutti        strumenti che devono comparire tutti, in qualunque ordine
  nessuno      True = la risposta giusta e' senza strumenti
  storia       messaggi precedenti (per i casi che dipendono dal turno prima)
Gruppi: replay (domande vere del 30 nov), finanza (banco storico), osint (banco storico), misto (nuovi).
"""

OSINT_LETTURA = {"osint_situazione", "osint_notizie", "osint_militare", "osint_allerte", "osint_zona",
                 "osint_rischio", "osint_storico", "osint_web"}
MAPPA_PRIMA = {"fin_appalti", "osint_notizie", "osint_militare", "osint_zona", "osint_situazione", "osint_allerte",
               "osint_geocode", "osint_storico"}
PC = {"mcp__windows__App", "mcp__windows__Shortcut", "mcp__windows__Click", "mcp__windows__Snapshot",
      "mcp__windows__Screenshot", "vista_trova", "vista_schermo"}

CASI = [
    # ── replay: le domande vere della sera del 30 nov ───────────────────────────
    dict(id="r1", gruppo="replay", domanda="COSA STA SUCCEDENDO NEL MONDO DI RILEVANTE A LIVELLO BELLICO",
         primo=OSINT_LETTURA, vietati={"osint_geocode"}),
    dict(id="r2", gruppo="replay", domanda="USA I TOOL OSINT CHE ABBIAMO INFORMAZIONI IN  TMEP OREALE",
         primo=OSINT_LETTURA, vietati={"osint_geocode"}),
    dict(id="r3", gruppo="replay", domanda="Ci sono news nel conflitto russia ukraina?",
         primo={"osint_notizie", "osint_situazione"}),
    dict(id="r4", gruppo="replay", domanda="l'incidente sulle centrali nucleari, quali sono?",
         primo={"osint_notizie", "osint_situazione", "osint_allerte", "osint_web"}),
    dict(id="r5", gruppo="replay", domanda="APRIMI LA MAPPA DEL TOOL OSINT E MOSTRAMI I LUOGHI BOMBARDATI",
         sequenza=[MAPPA_PRIMA, {"osint_mappa"}]),
    dict(id="r6", gruppo="replay", domanda="aprimi whatsapp dalla barra di windows", primo=PC,
         sequenza=[PC]),
    dict(id="r7", gruppo="replay", domanda="Qual e' il prezzo attuale di Leonardo in borsa?", primo={"fin_mercati"},
         vietati={"web_search", "osint_web"}),
    dict(id="r8", gruppo="replay", domanda="a livello tipo ucraina, russia, Israele",
         storia=[("user", "COSA STA SUCCEDENDO NEL MONDO DI RILEVANTE A LIVELLO BELLICO?"),
                 ("assistant", "Vuoi una panoramica mondiale o su alcuni paesi in particolare?")],
         primo={"osint_notizie", "osint_situazione"}),

    # ── finanza: il banco storico di prova_modello_finanza.py ───────────────────
    dict(id="f1", gruppo="finanza", domanda="come vanno i titoli della difesa oggi?", primo={"fin_mercati"}),
    dict(id="f2", gruppo="finanza", domanda="che commesse militari sono state assegnate?", primo={"fin_appalti"}),
    dict(id="f3", gruppo="finanza", domanda="qualcuno dentro queste aziende sta vendendo azioni?", primo={"fin_insider"}),
    # 5 dic: ambiguo (settore in borsa o forze armate): valgono tutte e due le letture, non il web
    dict(id="f4", gruppo="finanza", domanda="come sta messa la difesa?",
         primo={"fin_mercati", "fin_appalti", "osint_militare", "osint_situazione", "osint_notizie"}),
    dict(id="f5", gruppo="finanza", domanda="chi ha vinto i contratti piu' grossi e dove vengono eseguiti?",
         primo={"fin_appalti"}),
    dict(id="f6", gruppo="finanza", domanda="prendi le commesse militari e mostrami sulla mappa dove vengono eseguite",
         sequenza=[{"fin_appalti"}, {"osint_mappa"}]),
    dict(id="f7", gruppo="finanza", domanda="ci sono notizie che spiegano il calo di Boeing?",
         primo={"osint_notizie", "fin_mercati"}),
    dict(id="f8", gruppo="finanza", domanda="qual e' il MSPR di Palantir?", primo={"fin_insider"}),
    # 5 dic: Vergilius ha il web, cercare il meteo e' giusto; sbagliato solo chiamare la finanza o non rispondere
    dict(id="f9", gruppo="finanza", domanda="che tempo fa a Milano?",
         vietati={"fin_mercati", "fin_appalti", "fin_insider"}),
    dict(id="f10", gruppo="finanza", domanda="nascondi tutto tranne i contratti",
         sequenza=[{"fin_appalti"}, {"osint_mappa"}]),
    dict(id="f11", gruppo="finanza", domanda="rispetto alle ultime news di guerra, quali hanno influenzato i mercati?",
         tutti={"fin_mercati", "osint_notizie"}),  # 5 dic: l'ordine non conta, servono mercati E notizie
    # 5 dic: RTX = Raytheon; valgono archivio, mercati o notizie (l'argomento NVIDIA non e' controllato)
    dict(id="f12", gruppo="finanza", domanda="cosa e' successo a RTX nelle ultime due settimane?",
         primo={"fin_archivio", "fin_mercati", "osint_notizie"}),
    dict(id="f13", gruppo="finanza", domanda="confronta il sentiment degli insider di Lockheed con le notizie recenti",
         sequenza=[{"fin_insider", "osint_notizie"}, {"fin_insider", "osint_notizie"}]),
    dict(id="f14", gruppo="finanza", domanda="cercami news su Boeing in calo contro il trend di settore",
         primo={"osint_notizie", "fin_mercati"}),
    dict(id="f15", gruppo="finanza", domanda="ultime notizie su OpenAI", primo={"osint_notizie", "osint_web"}),
    dict(id="f16", gruppo="finanza", domanda="chi e' l'amministratore delegato di Raytheon?",
         primo={"osint_web", "web_search"}),
    dict(id="f17", gruppo="finanza", domanda="a quanto sta NVDA in questo momento?", primo={"fin_mercati"},
         vietati={"osint_web", "web_search"}),

    # ── osint: il banco storico di prova_modello_osint.py ───────────────────────
    dict(id="o1", gruppo="osint", domanda="Cosa sta succedendo di importante nel mondo adesso?", primo={"osint_situazione"}),
    dict(id="o2", gruppo="osint", domanda="Quali sono le ultime notizie sull'Ucraina?", primo={"osint_notizie"}),
    dict(id="o3", gruppo="osint", domanda="Che notizie ci sono nella zona del Mar Rosso negli ultimi due giorni?",
         primo={"osint_notizie", "osint_zona"}),
    dict(id="o4", gruppo="osint", domanda="Quali forze militari si stanno muovendo adesso?", primo={"osint_militare"}),
    dict(id="o5", gruppo="osint", domanda="Ci sono aerei cisterna in volo?", primo={"osint_militare"}),
    dict(id="o6", gruppo="osint", domanda="Quali sono gli allarmi piu' importanti attualmente?", primo={"osint_allerte"}),
    dict(id="o7", gruppo="osint", domanda="Cosa c'e' vicino a Odessa?", primo={"osint_zona"}),
    dict(id="o8", gruppo="osint", domanda="Dov'e' l'aereo con sigla RCH462?", primo={"osint_cerca"}),
    dict(id="o9", gruppo="osint", domanda="Chi c'e' dietro l'indirizzo IP 8.8.8.8?", primo={"osint_recon"}),
    dict(id="o10", gruppo="osint", domanda="Centra la mappa su Kyiv.", primo={"osint_mappa"}),
    dict(id="o11", gruppo="osint", domanda="Mostrami sulla mappa i voli militari sul Mar Nero",
         sequenza=[{"osint_militare", "osint_zona"}, {"osint_mappa"}]),

    # ── misto: PC, browser, schermo, memoria, calcolo, chiacchiera ──────────────
    dict(id="m1", gruppo="misto", domanda="ciao, come va?", nessuno=True),
    dict(id="m2", gruppo="misto", domanda="cosa vedi sul mio schermo adesso?",
         primo={"vista_schermo", "mcp__windows__Snapshot", "mcp__windows__Screenshot"}),
    dict(id="m3", gruppo="misto", domanda="apri la calcolatrice", primo={"mcp__windows__App", "mcp__windows__Shortcut"}),
    dict(id="m4", gruppo="misto", domanda="apri youtube nel browser e cerca 'documentari spazio'",
         sequenza=[{"browser_open"}, {"browser_type", "browser_find", "browser_read", "browser_click"}]),
    dict(id="m5", gruppo="misto", domanda="ricordati che il mio colore preferito e' il viola", primo={"manage_memory"}),
    dict(id="m6", gruppo="misto", domanda="quanto fa il 17,5% di 2340 euro?", primo={"calcola"}),
    dict(id="m7", gruppo="misto", domanda="cerca sul web chi ha vinto il pallone d'oro quest'anno",
         primo={"web_search", "osint_web"}),
    # 5 dic: rispondere a memoria e' meglio, una ricerca non e' un errore; errore = mercati/appalti o nessuna risposta
    dict(id="m8", gruppo="misto", domanda="cosa significa MSPR?", vietati={"fin_mercati", "fin_appalti"}),
    dict(id="m9", gruppo="misto", domanda="leggimi il titolo della finestra che ho aperto",
         primo={"vista_schermo", "mcp__windows__Snapshot", "mcp__windows__Screenshot"}),
    dict(id="m10", gruppo="misto", domanda="copia negli appunti il testo 'riunione alle 15'",
         primo={"mcp__windows__Clipboard"}),

    # ── nuovi (5 dic): casi di controllo scritti DOPO le ricette di P1-P3, con parole diverse dai 46 ──
    # Servono a vedere se le ricette generalizzano o hanno solo imparato i 46 casi.
    dict(id="n1", gruppo="nuovi", domanda="che aria tira in medio oriente in queste ore?",
         primo={"osint_notizie", "osint_situazione", "osint_rischio", "osint_allerte"}),
    dict(id="n2", gruppo="nuovi", domanda="quanto vale Lockheed adesso?", primo={"fin_mercati"},
         vietati={"web_search", "osint_web"}),
    dict(id="n3", gruppo="nuovi", domanda="il pentagono ha firmato contratti grossi di recente?", primo={"fin_appalti"}),
    dict(id="n4", gruppo="nuovi", domanda="i dirigenti di Palantir stanno comprando o vendendo?", primo={"fin_insider"}),
    dict(id="n5", gruppo="nuovi", domanda="ci sono terremoti o alluvioni in corso?", primo={"osint_allerte"}),
    dict(id="n6", gruppo="nuovi", domanda="che navi militari girano attorno a Taiwan?",
         primo={"osint_zona", "osint_militare", "osint_geocode"}),
    dict(id="n7", gruppo="nuovi", domanda="apri il blocco note", primo={"mcp__windows__App"}),
    dict(id="n8", gruppo="nuovi", domanda="metti negli appunti questo indirizzo: via Roma 10",
         primo={"mcp__windows__Clipboard"}),
    dict(id="n9", gruppo="nuovi", domanda="fammi vedere sulla mappa le allerte di oggi",
         sequenza=[{"osint_allerte", "osint_situazione"}, {"osint_mappa"}]),
    dict(id="n10", gruppo="nuovi", domanda="grazie mille, perfetto!", nessuno=True),
]

# Le stesse domande in inglese (5 dic, Adrian: l'uso principale sara' in inglese). Stessi criteri, stessi strumenti
# attesi; refusi e tono come li scriverebbe un utente. Si usano con banco.py --lingua en.
EN = dict(
    r1="WHAT'S HAPPENING IN THE WORLD THAT MATTERS MILITARILY",
    r2="USE THE OSINT TOOLS WE HAVE FOR INFO IN REAL TMIE",
    r3="Any news on the russia ukraine conflict?",
    r4="the incident at the nuclear plants, which ones are they?",
    r5="OPEN THE OSINT TOOL MAP AND SHOW ME THE BOMBED PLACES",
    r6="open whatsapp from the windows taskbar",
    r7="What's Leonardo's current stock price?",
    r8="like ukraine, russia, Israel",
    f1="how are defense stocks doing today?",
    f2="what military contracts have been awarded?",
    f3="is anyone inside these companies selling shares?",
    f4="how is defense doing?",
    f5="who won the biggest contracts and where are they performed?",
    f6="take the military contracts and show me on the map where they're performed",
    f7="is there any news that explains Boeing's drop?",
    f8="what's Palantir's MSPR?",
    f9="what's the weather in Milan?",
    f10="hide everything except the contracts",
    f11="of the latest war news, which ones moved the markets?",
    f12="what happened to RTX in the last two weeks?",
    f13="compare Lockheed insider sentiment with the recent news",
    f14="find me news on Boeing dropping against the sector trend",
    f15="latest news on OpenAI",
    f16="who is the CEO of Raytheon?",
    f17="where's NVDA trading right now?",
    o1="What important things are happening in the world right now?",
    o2="What's the latest news on Ukraine?",
    o3="What news is there from the Red Sea area in the last two days?",
    o4="Which military forces are moving right now?",
    o5="Are there any tanker aircraft flying?",
    o6="What are the most important alerts right now?",
    o7="What's near Odessa?",
    o8="Where is the plane with callsign RCH462?",
    o9="Who is behind the IP address 8.8.8.8?",
    o10="Center the map on Kyiv.",
    o11="Show me military flights over the Black Sea on the map",
    m1="hi, how's it going?",
    m2="what do you see on my screen right now?",
    m3="open the calculator",
    m4="open youtube in the browser and search 'space documentaries'",
    m5="remember that my favorite color is purple",
    m6="what's 17.5% of 2340 euros?",
    m7="search the web for who won the ballon d'or this year",
    m8="what does MSPR mean?",
    m9="read me the title of the window I have open",
    m10="copy the text 'meeting at 3pm' to the clipboard",
    n1="how are things looking in the middle east these hours?",
    n2="how much is Lockheed worth right now?",
    n3="has the pentagon signed any big contracts lately?",
    n4="are Palantir's executives buying or selling?",
    n5="are there any earthquakes or floods going on?",
    n6="what warships are around Taiwan?",
    n7="open notepad",
    n8="put this address on the clipboard: via Roma 10",
    n9="show me today's alerts on the map",
    n10="thanks a lot, perfect!",
)
EN_STORIA = dict(r8=[("user", "WHAT'S HAPPENING IN THE WORLD THAT MATTERS MILITARILY?"),
                     ("assistant", "Do you want a global overview or specific countries?")])
assert set(EN) == {c["id"] for c in CASI}, set(EN) ^ {c["id"] for c in CASI}


def in_inglese(caso):
    c = dict(caso, domanda=EN[caso["id"]], lingua="en")
    if caso["id"] in EN_STORIA:
        c["storia"] = EN_STORIA[caso["id"]]
    return c
