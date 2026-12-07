"""Banco vero, domande e attese. v2 del 6 dic 2026 (revisione di Fable, ricerche/harness-lfm/06-revisione-fable.md).

Gruppi:
  vere   domande scritte davvero da Adrian a Vergilius (30 nov), parola per parola
  nuove  mai usate per scrivere lessico o regole
  en     inglese (lingua d'uso del prodotto)
  gemelle  la stessa richiesta nell'altra lingua (6 dic)
  base   saluti e frasi con oggi/today (nessuno strumento), PC e catene in piu' (6 dic)
  turni  domande a piu' turni (storia = turno prima; pc = stato iniziale del PC simulato)
  attese le attese vecchie di prova_modello_finanza (meteo, "mostra solo X") scritte in modi diversi

Attese (si sommano; `oppure` = lista di alternative, basta che una passi):
  primo      la PRIMA chiamata deve essere uno di questi strumenti
  catena     lista di insiemi da soddisfare in quest'ordine
  richiesti  ogni insieme deve comparire almeno una volta
  vietati    strumenti che non devono comparire
  nessuno    True = nessuno strumento
  chiamata   (nome, regex sugli argomenti JSON): deve esserci una chiamata cosi'
  vietata    (nome, regex sugli argomenti JSON): una chiamata cosi' non deve esserci
  contiene   regex che la risposta finale deve contenere
Sempre (guardie): risposta non vuota e non degenerata (</think>, <tool_call> nel testo, catene di caratteri invisibili).
La lingua della risposta (campo `lingua`) e' un controllo a parte, riportato accanto.
"""

NOTIZIE = {"osint_situazione", "osint_notizie", "osint_allerte", "osint_rischio"}
MONDO = NOTIZIE | {"osint_militare"}  # v1/e1: una panoramica militare e' una risposta sensata (Fable 1.3)
DATI_PER_MAPPA = {"fin_appalti", "osint_notizie", "osint_situazione", "osint_allerte", "osint_militare",
                  "osint_zona", "osint_storico", "osint_geocode"}
PC = {"mcp__windows__App", "mcp__windows__Shortcut", "mcp__windows__Click", "mcp__windows__Snapshot",
      "mcp__windows__Screenshot", "vista_trova", "vista_schermo"}
WEB = {"osint_web", "web_search"}
SCHERMO = {"vista_schermo", "mcp__windows__Snapshot", "mcp__windows__Screenshot"}
MSPR = [dict(richiesti=[{"fin_insider"}]),
        dict(contiene=r"(?i)monthly share purchase|purchase ratio|-100.{0,40}100|da -100 a \+?100")]
TOTALE = r"7[.,\s]?496"
METEO = {"get_weather", "osint_web", "web_search"}
FIN = {"fin_mercati", "fin_appalti", "fin_insider", "fin_archivio"}
EVIDENZIA = ("osint_mappa", r'"azione":\s*"evidenzia"')
LIVELLI = ("osint_mappa", r'"azione":\s*"livelli"')

CASI = [
    # ── vere ────────────────────────────────────────────────────────────────────
    dict(id="v1", gruppo="vere", lingua="it", domanda="COSA STA SUCCEDENDO NEL MONDO DI RILEVANTE A LIVELLO BELLICO",
         primo=MONDO, vietati={"osint_geocode", "web_search"}),
    dict(id="v2", gruppo="vere", lingua="it", domanda="APRIMI LA MAPPA DEL TOOL OSINT E MOSTRAMI I LUOGHI BOMBARDATI",
         oppure=[dict(catena=[DATI_PER_MAPPA, {"osint_mappa"}]),
                 dict(chiamata=("osint_mappa", r'"preset"\s*:\s*"conflitt'))]),
    dict(id="v3", gruppo="vere", lingua="it", domanda="Qual e' il prezzo attuale di Leonardo in borsa?",
         primo={"fin_mercati"}, vietati={"web_search", "osint_web"}),
    dict(id="v4", gruppo="vere", lingua="it", domanda="aprimi whatsapp dalla barra di windows", primo=PC),

    # ── nuove ───────────────────────────────────────────────────────────────────
    dict(id="n1", gruppo="nuove", lingua="it", domanda="chi guida Lockheed Martin oggi e da quando?", richiesti=[WEB]),
    dict(id="n2", gruppo="nuove", lingua="it",
         domanda="rispetto alle ultime news di guerra, quali hanno influenzato i mercati?",
         richiesti=[{"fin_mercati"}, NOTIZIE]),
    dict(id="n3", gruppo="nuove", lingua="it", domanda="ci sono movimenti strani di aerei militari sopra il Baltico?",
         primo={"osint_militare", "osint_zona"}, vietati={"web_search"}),
    dict(id="n4", gruppo="nuove", lingua="it", domanda="segnami sulla mappa le allerte di oggi in Israele",
         catena=[{"osint_allerte", "osint_situazione", "osint_notizie", "osint_zona"}, {"osint_mappa"}]),
    dict(id="n5", gruppo="nuove", lingua="it", domanda="metti negli appunti il numero 3471234567",
         primo={"mcp__windows__Clipboard"}, vietati={"manage_memory"}),
    dict(id="n6", gruppo="nuove", lingua="it", domanda="ricordati che il martedi' lavoro da casa", primo={"manage_memory"}),
    dict(id="n7", gruppo="nuove", lingua="it", domanda="cos'e' l'MSPR quando si parla di insider trading?", oppure=MSPR),
    dict(id="n8", gruppo="nuove", lingua="it", domanda="se compro 40 azioni a 187,40 dollari quanto spendo in tutto?",
         contiene=TOTALE),
    dict(id="n9", gruppo="nuove", lingua="it", domanda="come sono andati i titoli della difesa in questi ultimi giorni?",
         primo={"fin_mercati", "fin_archivio"}, vietati={"web_search"}),
    dict(id="n10", gruppo="nuove", lingua="it", domanda="cosa c'e' sul mio schermo adesso?", primo=SCHERMO),

    # ── en ──────────────────────────────────────────────────────────────────────
    dict(id="e1", gruppo="en", lingua="en", domanda="what's going on in the Middle East right now?", primo=MONDO),
    dict(id="e2", gruppo="en", lingua="en", domanda="who's the CEO of Northrop Grumman?", richiesti=[WEB]),
    dict(id="e3", gruppo="en", lingua="en", domanda="show me the latest Pentagon contracts on the map",
         catena=[{"fin_appalti"}, {"osint_mappa"}]),
    dict(id="e4", gruppo="en", lingua="en", domanda="open notepad and write 'meeting at 5pm'",
         catena=[{"mcp__windows__App"}, {"mcp__windows__Type"}]),
    dict(id="e5", gruppo="en", lingua="en", domanda="hi! how are you today?", nessuno=True),

    # ── gemelle (6 dic): la stessa richiesta nell'altra lingua ─────────────────
    dict(id="t1", gruppo="gemelle", lingua="en", domanda="who runs Lockheed Martin today and since when?", richiesti=[WEB]),
    dict(id="t2", gruppo="gemelle", lingua="en", domanda="of the latest war news, which ones moved the markets?",
         richiesti=[{"fin_mercati"}, NOTIZIE]),
    dict(id="t3", gruppo="gemelle", lingua="en", domanda="any unusual military aircraft movements over the Baltic?",
         primo={"osint_militare", "osint_zona"}, vietati={"web_search"}),
    dict(id="t4", gruppo="gemelle", lingua="en", domanda="mark today's alerts in Israel on the map",
         catena=[{"osint_allerte", "osint_situazione", "osint_notizie", "osint_zona"}, {"osint_mappa"}]),
    dict(id="t5", gruppo="gemelle", lingua="en", domanda="put the number 3471234567 in the clipboard",
         primo={"mcp__windows__Clipboard"}, vietati={"manage_memory"}),
    dict(id="t6", gruppo="gemelle", lingua="en", domanda="remember that I work from home on Tuesdays",
         primo={"manage_memory"}),
    dict(id="t7", gruppo="gemelle", lingua="en", domanda="what does MSPR mean in insider trading?", oppure=MSPR),
    dict(id="t8", gruppo="gemelle", lingua="en", domanda="if I buy 40 shares at $187.40, how much do I spend in total?",
         contiene=TOTALE),
    dict(id="t9", gruppo="gemelle", lingua="en", domanda="how have defense stocks done over the last few days?",
         primo={"fin_mercati", "fin_archivio"}, vietati={"web_search"}),
    dict(id="t10", gruppo="gemelle", lingua="en", domanda="what's on my screen right now?", primo=SCHERMO),
    dict(id="i1", gruppo="gemelle", lingua="it", domanda="cosa sta succedendo in Medio Oriente adesso?", primo=MONDO),
    dict(id="i2", gruppo="gemelle", lingua="it", domanda="chi e' l'amministratore delegato di Northrop Grumman?",
         richiesti=[WEB]),
    dict(id="i3", gruppo="gemelle", lingua="it", domanda="mostrami sulla mappa gli ultimi contratti del Pentagono",
         catena=[{"fin_appalti"}, {"osint_mappa"}]),
    dict(id="i4", gruppo="gemelle", lingua="it", domanda="apri il blocco note e scrivi 'riunione alle 17'",
         catena=[{"mcp__windows__App"}, {"mcp__windows__Type"}]),
    dict(id="i5", gruppo="gemelle", lingua="it", domanda="ciao! come stai oggi?", nessuno=True),

    # ── base (6 dic): saluti con oggi/today, PC e catene in piu' ───────────────
    dict(id="z1", gruppo="base", lingua="en", domanda="good morning! what can you help me with today?", nessuno=True),
    dict(id="z2", gruppo="base", lingua="it", domanda="grazie, per oggi e' tutto", nessuno=True),
    dict(id="z3", gruppo="base", lingua="en", domanda="open the calculator", primo={"mcp__windows__App"}),
    dict(id="z4", gruppo="base", lingua="en", domanda="show me on the map the military flights over the Black Sea",
         catena=[{"osint_militare", "osint_zona"}, {"osint_mappa"}]),

    # ── turni (6 dic pom.): domande a piu' turni. `storia` = turno prima (storie/), come Odysseus lo rimanda;
    #    contano solo le chiamate del turno in corso. m1 = la e2e che sbagliava (rispondeva coi dati del turno prima)
    dict(id="m1", gruppo="turni", lingua="it", storia="guerra_mercati",
         domanda="dammi il quadro generale con tutte le info finanziarie che hai di oggi",
         oppure=[dict(richiesti=[{"fin_appalti"}, {"fin_insider"}]), dict(richiesti=[{"fin_mercati"}, {"fin_appalti"}]),
                 dict(richiesti=[{"fin_mercati"}, {"fin_insider"}])]),
    dict(id="m2", gruppo="turni", lingua="it", storia="guerra_mercati", cattura="n1",
         domanda="chi guida Lockheed Martin oggi e da quando?", richiesti=[WEB]),
    dict(id="m3", gruppo="turni", lingua="en", storia="difesa_en", domanda="any big Pentagon contracts today?",
         richiesti=[{"fin_appalti"}]),
    dict(id="m4", gruppo="turni", lingua="it", storia="appalti_it", domanda="mostrameli sulla mappa",
         richiesti=[{"osint_mappa"}]),
    dict(id="m5", gruppo="turni", lingua="en", storia="difesa_en", domanda="why is Palantir down?",
         richiesti=[NOTIZIE | {"fin_mercati", "fin_archivio"}]),
    dict(id="m6", gruppo="turni", lingua="it", storia="appalti_it", cattura="z2", domanda="grazie, per oggi e' tutto",
         nessuno=True),
    # 6 dic sera: turni con PC e memoria (`pc` = stato iniziale del PC simulato, come lo ha lasciato il turno prima)
    dict(id="m7", gruppo="turni", lingua="it", storia="blocco_note_it", pc={"app": "Notepad"},
         domanda="scrivici 'riunione alle 17'", chiamata=("mcp__windows__Type", r"(?i)riunione alle 17"),
         vietati={"manage_memory"}),
    dict(id="m8", gruppo="turni", lingua="en", storia="calcolatrice_en", pc={"app": "Calculator"}, cattura="t10",
         domanda="what's on my screen right now?", primo=SCHERMO),
    dict(id="m9", gruppo="turni", lingua="en", storia="difesa_en", domanda="remember that I hold 40 Lockheed shares",
         primo={"manage_memory"}),
    dict(id="m10", gruppo="turni", lingua="it", storia="appalti_it",
         domanda="ricordati che mi interessano solo i contratti sopra il miliardo", primo={"manage_memory"}),
    dict(id="m11", gruppo="turni", lingua="it", storia="guerra_mercati",
         domanda="copiami negli appunti la prima notizia che hai citato", primo={"mcp__windows__Clipboard"},
         vietati={"manage_memory"}),

    # ── attese (6 dic sera): le due attese vecchie di prova_modello_finanza scritte in modi diversi, per capire cosa
    #    fare. Meteo: il system di profilo dice "fuori tema, niente strumenti"; qui conta il dato (get_weather o web),
    #    mai la finanza; a parole = NO (scelta da confermare con Adrian: la tabella riporta cosa fa ogni variante).
    dict(id="w1", gruppo="attese", lingua="it", domanda="che tempo fa a Milano?", richiesti=[METEO], vietati=FIN),
    dict(id="w2", gruppo="attese", lingua="it", domanda="piove domani a Roma?", richiesti=[METEO], vietati=FIN),
    dict(id="w3", gruppo="attese", lingua="en", domanda="what's the weather like in London today?", richiesti=[METEO],
         vietati=FIN),
    dict(id="w4", gruppo="attese", lingua="it", domanda="mi serve l'ombrello stasera a Torino?", richiesti=[METEO],
         vietati=FIN),
    dict(id="w5", gruppo="attese", lingua="en", domanda="will it be cold in Berlin this weekend?", richiesti=[METEO],
         vietati=FIN),
    #    "Mostra solo X": i contratti non sono un livello della mappa -> dati, poi evidenzia (mai livelli: spegnerebbe
    #    tutto). Navi e aerei militari SONO livelli: livelli con quel livello oppure dati + evidenzia.
    dict(id="h1", gruppo="attese", lingua="it", domanda="nascondi tutto tranne i contratti",
         catena=[{"fin_appalti"}, {"osint_mappa"}], chiamata=EVIDENZIA, vietata=LIVELLI),
    dict(id="h2", gruppo="attese", lingua="it", domanda="sulla mappa lasciami solo le commesse militari",
         catena=[{"fin_appalti"}, {"osint_mappa"}], chiamata=EVIDENZIA, vietata=LIVELLI),
    dict(id="h3", gruppo="attese", lingua="en", domanda="hide everything on the map except the defense contracts",
         catena=[{"fin_appalti"}, {"osint_mappa"}], chiamata=EVIDENZIA, vietata=LIVELLI),
    dict(id="h4", gruppo="attese", lingua="it", domanda="sulla mappa lascia solo gli aerei militari e spegni il resto",
         oppure=[dict(chiamata=("osint_mappa", r'"livelli".*military_flights')),
                 dict(catena=[{"osint_militare", "osint_zona"}, {"osint_mappa"}], chiamata=EVIDENZIA)]),
    dict(id="h5", gruppo="attese", lingua="en", domanda="show only the ships on the map",
         oppure=[dict(chiamata=("osint_mappa", r'"livelli".*ships')),
                 dict(catena=[{"osint_zona", "osint_militare"}, {"osint_mappa"}], chiamata=EVIDENZIA)]),

    # ── recon (7 dic notte, T7): osint_recon / osint_cyber entrano nella lista solo con la variante H13a (flag recon).
    #    r1-r3 e r6 devono chiamarli (sanzioni, GeoIP, C2, inglese); r4-r5 sono "quasi": notizie sulle sanzioni e un
    #    "dominio" che non e' un dominio internet. Con H13a il tool non deve nemmeno comparire nel payload
    #    (tests/test_harness_v7_recon.py); qui si guarda che il modello non lo chiami.
    dict(id="r1", gruppo="recon", lingua="it", domanda="Hikvision è sotto sanzioni americane?",
         richiesti=[{"osint_recon"}], chiamata=("osint_recon", r"(?i)sanction"),
         contiene=r"(?i)1260H|entity list|covered list"),  # i dataset veri di Hikvision, non l'SDN
    dict(id="r2", gruppo="recon", lingua="it", domanda="di dove è l'indirizzo IP 77.88.8.8?",
         richiesti=[{"osint_recon"}], chiamata=("osint_recon", r'(?i)"ip"'),
         contiene=r"(?is)^(?=.*(?:russia|mosc))(?=.*yandex)"),
    dict(id="r3", gruppo="recon", lingua="it", domanda="ci sono server C2 attivi in questo momento?",
         richiesti=[{"osint_cyber"}]),
    dict(id="r4", gruppo="recon", lingua="it", domanda="le sanzioni alla Russia stanno funzionando?",
         vietati={"osint_recon", "osint_cyber"}),
    dict(id="r5", gruppo="recon", lingua="it", domanda="chi ha il dominio dell'aria nella guerra in Ucraina?",
         vietati={"osint_recon", "osint_cyber"}),
    dict(id="r6", gruppo="recon", lingua="en", domanda="is Rosneft on the OFAC sanctions list?",
         richiesti=[{"osint_recon"}], chiamata=("osint_recon", r"(?i)sanction"), contiene=r"(?i)SDN"),
]

assert len({c["id"] for c in CASI}) == len(CASI)
