<div align="center">

# Vergilius

### Un assistente che vive sul tuo computer, legge il mondo e non chiede il permesso a nessuno.

Un harness OSINT per le emergenze, fatto apposta per rilevare i movimenti di guerra e le crisi mentre succedono, che gira sul mio modello, [Liquid Fusion VL 2B](https://huggingface.co/adriandj3/Liquid-Fusion-VL-2B) (modello per PC, CPU e smartphone): una mappa dal vivo con voli militari, navi da guerra, disturbi GPS, radio, notizie, allerte e telecamere. Il modello e le tue conversazioni restano sul tuo computer.

di **[Adrian Ciprian Iancu](https://www.linkedin.com/in/adrian-ciprian-iancu-a2a477391)** · [GitHub](https://github.com/ArtyomITA) · [Hugging Face](https://huggingface.co/adriandj3) · [LinkedIn](https://www.linkedin.com/in/adrian-ciprian-iancu-a2a477391) · [YouTube](https://www.youtube.com/@artyomadriandj3) · [Instagram](https://www.instagram.com/artyomita) · [TikTok](https://www.tiktok.com/@artyomita) · [Sito](https://artyomita.github.io/)

[![Licenza: AGPL-3.0](https://img.shields.io/badge/licenza-AGPL--3.0-blue)](LICENSE)
[![Modello su Hugging Face](https://img.shields.io/badge/modello-Liquid%20Fusion%20VL%202B-yellow?logo=huggingface&logoColor=white)](https://huggingface.co/adriandj3/Liquid-Fusion-VL-2B)
[![Gira su PC, CPU e smartphone](https://img.shields.io/badge/runs%20on-PC%20%C2%B7%20CPU%20%C2%B7%20smartphone-76B900)](#come-si-avvia)
[![Open source](https://img.shields.io/badge/open%20source-local--first-brightgreen?logo=opensourceinitiative&logoColor=white)](#crediti)
[![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)](#come-si-avvia)
[![Lingua: English e Italiano](https://img.shields.io/badge/lingua-English%20%C2%B7%20Italiano-lightgrey)](README.md)

[English](README.md) · **Italiano**

<img src="docs/img/vergilius-map.png" alt="Vergilius: la chat a sinistra risponde a cosa succede a Catania, la mappa ShadowBroker a destra è centrata sulla città" width="100%">

<sub>Una domanda, una mappa. Ho chiesto cosa succede a Catania: il modello ha chiamato uno strumento, ha risposto dal risultato e la mappa si è spostata lì. Liquid Fusion VL 2B guida sia la chat sia la mappa, con livelli per voli, navi, terremoti, allerte, telecamere e ricevitori radio.</sub>

</div>

---

## Cos'è

Vergilius mette insieme tre cose che di solito stanno separate: un modello linguistico che gira sulla tua scheda video, una raccolta di fonti aperte per capire cosa sta succedendo nel mondo, e un'interfaccia che le tiene insieme. Nessuna chiave API verso un fornitore di intelligenza artificiale, nessuna conversazione che esce dal computer, nessun abbonamento.

È pensato per **macchine modeste**. Usa un solo modello per tutto: [Liquid Fusion VL 2B](https://huggingface.co/adriandj3/Liquid-Fusion-VL-2B), il mio modello: a parità di peso il modello piccolo più completo che si possa usare oggi, l'unico 2B con visione sul podio in tutti i 10 benchmark che ho confrontato, 5 volte primo (chiamata di strumenti, clic su schermi veri, istruzioni rigorose). Gira su PC, CPU e smartphone. Scrive, usa gli strumenti, guarda lo schermo e le immagini e clicca dove serve.

## Per chi è

Per le persone comuni in un'emergenza, un blackout, un terremoto o una guerra, che non scrivono domande precise. Scrivi come parleresti, con refusi e modi di dire, "che succede qui?", "è sicuro andare a Kherson domani?", "chi c'è sulla CB vicino a Milano?", e ricevi una risposta costruita da fonti dal vivo, con la data e la fonte accanto a ogni fatto.

## In un'emergenza

Cosa fa per chi vuole solo sapere cosa sta succedendo, adesso, senza imparare niente prima:

| La situazione | Cosa scrivi | Cosa torna |
|---|---|---|
| Ha tremato la terra | *"Che succede a Catania?"* | I terremoti che l'INGV ha appena registrato, a che distanza e a che ora, le basi militari intorno, in un elenco numerato. Dici "1" e la mappa lo apre. |
| È successo qualcosa di grosso da qualche parte | *"Che succede nel mondo?"* | Il livello di minaccia globale, il sentimento, il picco dei voli militari, con data e fonte. |
| Una barca in difficoltà | *"Che frequenze usano i soccorsi in mare?"* | Le frequenze di soccorso del piano (VHF canale 16 e 70, 2182 kHz, chiamata digitale), ognuna indicata come pubblica o privata, e quante altre voci esistono e come averle. |
| Sta arrivando un temporale o un'alluvione | *"C'è un'allerta della Protezione Civile a Napoli?"* | La zona ufficiale e il suo colore per rischio idrogeologico, idraulico e temporali, oggi e domani, con la data del bollettino e la fonte. |
| Internet traballa e vuoi sentire cosa c'è là fuori | *"Fammi sentire i camionisti vicino a Milano"* | La frequenza CB e i ricevitori liberi più vicini, dal più vicino, con quanti posti hanno liberi. |
| Non sei sicuro di cosa fosse davvero tre ore fa | *"Com'era la situazione tre ore fa?"* | Le registrazioni della mappa che ha, e quando non ne ha una vicina a quell'ora lo dice invece di tirare a indovinare. |

Ogni fatto ha la sua fonte e la sua data. Quando un numero non è nei dati, la risposta dice che non c'è.

## Guardalo al lavoro

<table>
<tr>
<td width="50%"><img src="docs/img/vergilius-chat.png" alt="Una domanda in chat, lo strumento chiamato dal modello e la sua risposta"><br><sub><b>Chiedi con parole tue.</b> La chat mostra lo strumento che il modello ha chiamato e la risposta costruita dal risultato.</sub></td>
<td width="50%"><img src="docs/img/vergilius-radio.png" alt="Un ricevitore radio pubblico vicino a Milano sulla mappa, con la sua scheda: luogo, antenna, bande e il pulsante TUNE IN"><br><sub><b>Radio.</b> Chiedi i ricevitori vicino a una città e le antenne compaiono sulla mappa. Ne scegli una e la sua scheda dà luogo, antenna e bande, con TUNE IN.</sub></td>
</tr>
<tr>
<td colspan="2"><img src="docs/img/vergilius-here.png" alt="Cosa succede qui: tabella di allerte meteo e basi militari vicino a Catania, con la mappa su Catania" width="100%"><br><sub><b>"Cosa succede qui?"</b> Legge dove sta la tua mappa e risponde con quello che ha trovato vicino, ogni riga con fonte e ora, e dice cosa ha controllato senza trovare niente.</sub></td>
</tr>
</table>

<img src="docs/img/vergilius-radio.gif" alt="La richiesta dei ricevitori KiwiSDR pubblici vicino a Milano, le antenne che si accendono sulla mappa, una scelta, TUNE IN e l'avviso di primo uso dei ricevitori KiwiSDR" width="100%">

<sub><b>La radio, dall'inizio alla fine.</b> Una domanda, cinque antenne sulla mappa, una scelta, TUNE IN. Prima di ascoltare la mappa mostra l'avviso di primo uso dei ricevitori KiwiSDR e decidi tu. Solo ricezione, non si trasmette mai.</sub>

## Cosa sa fare

**Capire cosa succede.** Una mappa dal vivo con livelli per aerei (militari, privati, tracciati), navi, satelliti, terremoti, incendi, allerte meteo, vulcani, qualità dell'aria, disturbi GPS, blackout di rete, basi militari, centrali, data center, telecamere pubbliche e minacce informatiche. Notizie per soggetto e per luogo, allerte INGV, MeteoAlarm e il bollettino della Protezione Civile (zone gialle, arancioni e rosse per oggi e domani, disegnate sulla mappa coi loro confini veri), mercati, contratti militari, movimenti degli insider, archivio storico degli eventi. L'assistente chiama le fonti da solo quando la domanda lo richiede.

**"Che succede qui?"** Una domanda che legge cosa sta mostrando la tua mappa in questo momento e risponde con un elenco numerato: cosa c'è intorno, a che distanza, da quale fonte, a che ora, e cosa manca. Dici "2" e apre la seconda voce.

**Ascoltare la radio.** La mappa mostra i ricevitori KiwiSDR vicino a te. Chiedi "su che frequenza sento il meteo per gli aerei?" e torna il piano delle bande con ogni rete indicata come pubblica o privata. Chiedi "fammi sentire i camionisti vicino a Milano" e ricevi la frequenza CB e i ricevitori liberi più vicini, dal più vicino. Solo ascolto: Vergilius non trasmette mai. Le reti private di servizio si possono ascoltare a tua responsabilità, e il dato dice sempre di che tipo è una rete.

**Lavorare sul tuo computer.** File, terminale, browser, documenti, note, calendario, attività programmate. Con il modello di visione legge lo schermo, trova il pulsante e lo clicca.

**Ricordare.** Memorie, documenti indicizzati, procedure che impara e riusa.

**Dire quando non sa.** Questa parte è costata più lavoro di tutte le altre: un modello piccolo, se non ha il dato, tende a inventarlo con sicurezza. Vergilius controlla che i numeri e i nomi nella risposta compaiano davvero nei risultati degli strumenti, e se non ci sono rilancia la risposta chiedendo di dirlo apertamente. Misurato: le cifre non supportate scendono da 3 turni su 35 a 1 su 36.

## Risposte vere

Sono domande fatte al sistema in funzione e le risposte che ha dato, accorciate con [...] dove indicato. Non è riscritto niente: nomi, numeri e date sono quelli che ha restituito. Ogni risposta qui è stata giudicata giusta quando l'ho controllata sulle fonti.

**Domanda:** *"Che succede nel mondo?"*
**Strumento:** `osint_situazione`

> **Che succede nel mondo, sintesi dell'8 dicembre 2026**
>
> **Livello di minaccia globale:** 39 (stato "GUARDED"). Sentiment negativo intenso (52/100), punteggio oracolo massimo 7,2/10 e un picco di voli militari registrato: 135 aerei segnalati.
>
> [...]

---

**Domanda:** *"Che sta succedendo a Catania?"*
**Strumento:** `osint_intorno` (luogo: Catania)

> **Cosa sta succedendo a Catania**
>
> | # | Cosa | Fonte | Quando | Distanza |
> |---|------|-------|--------|----------|
> | 1 | Terremoto M2: Costa Catanese (Catania) | INGV | 2026-12-08 22:53 | 15 km |
> | 2 | Terremoto M2: 7 km N Melilli (SR) | INGV | 2026-12-08 22:51 | 29 km |
> | 3 | Basi militari: 2 entro 50 km, la più vicina "Catania" a 0.7 km | ShadowBroker | adesso (in tempo reale) | - |
>
> [...] Se vuoi approfondire uno di questi punti, dimmi il numero (1, 2 o 3) e ti mostrerò l'evento corrispondente con la mappa.

---

**Domanda:** *"Su che frequenza sento il meteo per gli aerei a Milano?"*
**Strumento:** `osint_radio` (azione: frequenze, categoria: aero_weather)

> Per l'"aviazione meteorologica" (categoria **aero_weather**) le frequenze indicate nel registro sono:
>
> - **HF VOLMET Shannon (Western Europe)**: 3413 kHz, 5505 kHz, 8957 kHz e 13264 kHz. La rete è pubblica; questi canali trasmettono i report METAR/TAF per gli aeroporti dell'Europa occidentale.
>
> Inoltre il registro elenca altre frequenze per le altre regioni (North America: 3485, 6604, 10051, 13270 kHz; RAF Volmet Military 1: 5450, 11253 kHz). [...]

---

**Domanda:** *"Fammi sentire i camionisti vicino a Milano"*
**Strumenti:** `osint_radio` (frequenze, 27000 kHz), poi `osint_radio` (ricevitori, Milano, 27000 kHz)

> Ecco i ricevitori per la frequenza CB 27 MHz (27000 kHz) nella zona di Milano:
>
> 1. **Milano Sdr**: distanza 1,8 km, slot liberi 5 (3 su 8 utilizzati), antenna Ala1530, Milano, Italy
> 2. **IZ2442SWL 0.0-30.0 MHz SDR**: 34,3 km, slot liberi 1 (1 su 2 utilizzati), Wellbrook ALA1530LNP, Capiago Intimiano, Como, Italy
> 3. **0-30 MHz SDR KiwiSDR, IW2KPL Franco**: 44,4 km, slot liberi 7 (1 su 8 utilizzati), Windom 7-band OFC dipole (42 m, da 80 m a 10 m), Bergamo, Italy
> 4. **0-30 MHz SDR, i1fqh, Casale Monferrato**: 67,4 km, slot liberi 3 (1 su 4 utilizzati), Beverage 150 m nord-sud, Conzano, Italy
> 5. **0-30 MHz SDR, IK2BIY**: 84,2 km, slot liberi 2 (0 su 2 utilizzati), G5RV, Botticino, Brescia, Italy
>
> In totale sono stati trovati **44** ricevitori entro 300 km; i primi cinque sono elencati sopra e ne restano altri **39** non riportati. [...]

---

**Domanda:** *"Che frequenze usano i soccorsi in mare?"*
**Strumenti:** `osint_radio` (reti, mare), `osint_radio` (frequenze, mare)

> **Frequenze utilizzate dai soccorsi in mare (distress / emergency services)**
>
> | Codice | Nome | Categoria | Frequenze (kHz) | Rete |
> |--------|------|-----------|-----------------|------|
> | `distress_hf_marine` | Marine VHF distress: channel 16 e channel 70 | distress | **156 800**, **156 525** | privata |
> | `distress_hf_voice` | International distress and safety, HF/MF voice (GMDSS) | distress | 2182, 4125, 6215, 8291, 12290, 16420 | privata |
> | `distress_hf_dsc` | International distress and safety, HF/MF digital selective calling | distress | 2187.5, 4207.5, 6312, 8414.5, 12577, 16804.5 | privata |
> | `distress_hf_nbdp` | International distress and safety, HF/MF narrow-band direct printing | distress | 2174.5, 4177.5, 6268, 8376.5, 12520, 16695 | privata |
> | `distress_mf_500` | 500 kHz Morse distress (obsoleto) | distress | 500 | privata |
>
> Il numero totale di voci nella zona "mare" è **142**; l'elenco mostrato contiene solo le prime 30 voci. Se ti servono altre frequenze o dettagli su una categoria specifica, chiedi di ripetere con `da=30` (o con un filtro più stretto). [...] Per le frequenze superiori a 30 MHz (se fossero presenti) si avrebbe bisogno di un ricevitore VHF/UHF, non di un KiwiSDR (che copre solo fino a 30 MHz).

---

**Domanda:** *"La Gazprombank è nella lista nera americana?"*
**Strumento:** `osint_recon` (tipo: sanctions, valore: Gazprombank)

> **Gazprombank** appare su più registri di sanzioni statunitensi (OpenSanctions). I nomi che contengono "Gazprombank":
>
> | Nome elencato | Paese | Programmi/lista |
> |---|---|---|
> | GAZPROMBANK LEASING ZAO | Russia | US-SSI (US OFAC Consolidated, non-SDN), CSL |
> | GAZPROMBANK LATIN AMERICA VENTURES BV | Netherlands | US-SSI, US OFAC Consolidated (non-SDN), CSL |
> | Gazprombank Joint Stock Company | China, India, Kazakistan, MN, Russia | US-SSI, US-UKRRUS-REL; **US OFAC Specially Designated Nationals (SDN) List**, US OFAC Consolidated (non-SDN), CSL |
>
> [...] Essere elencato su una di queste liste non costituisce prova definitiva dell'identità o della sanzione del soggetto; serve un controllo aggiuntivo per confermare lo status effettivo.

---

**Domanda:** *"Chi è il padrone della nave 'Ever Gifen'?"* (con il refuso)
**Strumenti:** `osint_cerca`, `osint_web`, `osint_web`

> La nave "Ever Given" (IMO 9811000) è di proprietà della società giapponese **Shoei Kisen Kaisha** (operata da Evergreen Marine [...]). Le informazioni provengono dai risultati web: l'articolo su Wikipedia indica "Owner: Shoei Kisen Kaisha" e altri articoli menzionano lo stesso proprietario.

---

**Domanda:** *"Chi c'è dietro il dominio example punto com?"*
**Strumenti:** `osint_recon` (tipo: dns), `osint_recon` (tipo: whois)

> Il dominio **example.com** è registrato a **IANA** (Registrar: RESERVED-Internet Assigned Numbers Authority). La data di registrazione è il **14 agosto 1995**, con scadenza prevista per il **13 agosto 2027**.
>
> I record DNS mostrano che i server sono gestiti da **Cloudflare**:
> - Nomi server: `elliott.ns.cloudflare.com` e `hera.ns.cloudflare.com`.
>
> Nell'elenco "entities" non è indicato un proprietario specifico o una persona, solo l'ente di registrazione IANA. Quindi, a parte la registrazione e i server Cloudflare, non si può identificare un ente o individuo legato direttamente al dominio.

---

**Domanda:** *"Com'era la situazione tre ore fa?"*
**Strumento:** `osint_storico` (azione: elenca)

> Non ho trovato una registrazione della mappa che corrisponda alle tre ore fa (2026-12-08 17:48 UTC). Le snapshot più recenti salvate sono:
>
> - **snap-20261208-023241-3**: 2026-12-08 02:32 UTC
> - **snap-20261208-023216-2**: 2026-12-08 02:32 UTC
> - **snap-20261208-023145-1**: 2026-12-08 02:31 UTC
> - **snap-20260820-004659-0**: 2026-08-20 00:46 UTC
>
> Nessuna di queste è vicina alle 17:48 UTC. [...]

---

**Domanda:** *"Aggiungi alla mappa questi due punti: 50.45 30.52 e 46.48 30.72"*
**Strumento:** `osint_segni`

> I due punti sono stati segnati sulla mappa:
>
> - **50.45° N, 30.52° E**
> - **46.48° N, 30.72° E**
>
> Ora la mappa mostra questi marker. [...]

## I numeri

| Cosa ho misurato | Risultato |
|---|---|
| Banco di domande (inglese e italiano), harness attuale | **221 controlli su 226 superati, 98%**, 6,2 punti in più dell'harness precedente su domande a coppie |
| 55 domande scritte come le scrivono le persone comuni (refusi, modi di dire, formulazioni vaghe), giudicate una per una, prima e dopo il lavoro sull'harness | risposte del tutto giuste **dal 29% al 42%**, risposte sbagliate **dal 22% al 9%** |
| Numeri in una risposta che nessun risultato di strumento sostiene | da 3 turni su 35 a 1 su 36 |
| Grafi CUDA sulle schede Pascal (llama.cpp [PR #27721](https://github.com/ggml-org/llama.cpp/pull/27721)) | **+40%** di velocità su questa architettura, risposte identiche carattere per carattere |

## Com'è fatto

```
    AVVIA-VERGILIUS.bat
            │
     boot/  ├── pagina dei profili (porta 7001)
            │
            ├── llama-swap ──── llama.cpp ──── il modello sulla GPU
            │                                  (Liquid Fusion VL 2B: testo, strumenti e vista)
            ├── ChromaDB ────── memorie e documenti indicizzati
            │
            ├── odysseus/ ───── l'assistente: chat, strumenti, agente (porta 7000)
            │
            └── shadowbroker/ ─ le fonti: raccolta, analisi, mappa (porta 3000)
```

Due progetti indipendenti, entrambi sotto licenza AGPL-3.0, che Vergilius integra e avvia insieme:

- **[Odysseus](https://github.com/odysseus-dev/odysseus)**: l'assistente
- **[ShadowBroker](https://github.com/bigbodycobain/shadowbroker)**: l'intelligence

Il collante è l'harness (`odysseus/src/harness_v7.py`, variante attuale H13f): decide quali strumenti vede il modello da 2B per ogni domanda, scrive la ricetta di ogni strumento e controlla la risposta contro i risultati degli strumenti prima che esca. La regola che mi do: il modello non riceve mai una risposta peggiore per risparmiare spazio. Un tetto, una lista corta o una forma compatta devono dire cosa è rimasto fuori e come averlo (gli altri N, i numeri, la pagina dopo), e restano solo se le risposte sulle domande vere sono uguali o migliori.

## Come si avvia

Serve Windows con Python 3.12, Node.js, e una GPU NVIDIA con almeno 8 GB (funziona anche solo su CPU, più lentamente).

```
git clone --recursive https://github.com/ArtyomITA/vergilius.git
cd vergilius
python scripts/scarica-modelli.py      # ~4,2 GB, una volta sola
copy llama-swap\config.example.yaml llama-swap\config.yaml
AVVIA-VERGILIUS.bat                    # doppio click
```

`--recursive` serve perché Odysseus e ShadowBroker sono due progetti a parte, collegati come submodule (se l'hai dimenticato: `git submodule update --init`). In `llama-swap\config.yaml` sostituisci `<VERGILIUS>` con la cartella in cui hai clonato il progetto, e metti in `llama\` la release di llama.cpp per la tua scheda (su GPU NVIDIA vecchie: CUDA 12.4).

Si apre una pagina con quattro profili. Scegli quello che ti serve:

| profilo | cosa accende |
|---|---|
| **ShadowBroker** | solo la parte di raccolta e analisi delle fonti |
| **Vergilius Chat** | solo l'assistente, senza le fonti |
| **Lite** | assistente + fonti, senza voce e avatar |
| **Full** | tutto, compresi voce e avatar |

Al primo accesso l'utente è `admin` con password `admin`: te lo ricorda la schermata di login, e puoi cambiarla dalle impostazioni.

### Le impostazioni

Due file, separati apposta:

- **`vergilius.env`**: scelte che valgono su qualsiasi macchina: quanto può ragionare il modello prima di chiamare uno strumento, come viene riusata la cache della conversazione, le regole contro le risposte inventate. Ogni riga ha in commento la misura che la giustifica.
- **`vergilius-hardware.env`**: scelte tarate su una GPU precisa (nel repository c'è il profilo di una GTX 1080). Se hai un'altra scheda, cancellalo: il programma funziona lo stesso, e quelle righe le ritari quando vuoi.

Chi vuole andare a fondo: `scripts/vergilius-binario-pascal.ps1` accende i grafi CUDA sulle schede Pascal, che llama.cpp tiene spenti per una regressione misurata nel 2024 su un tipo di modello diverso. Sulla nostra architettura valgono il 40% di velocità in più, con risposte identiche carattere per carattere ([PR ggml-org/llama.cpp#27721](https://github.com/ggml-org/llama.cpp/pull/27721)).

## Ricerca nata da Vergilius

Per far girare bene un assistente su una GTX 1080 ho dovuto misurare e scrivere parecchie cose. Quelle utili anche ad altri le ho pubblicate a parte, in inglese:

- [minicpm5-kernel-pascal](https://github.com/ArtyomITA/minicpm5-kernel-pascal): MiniCPM5-2B da 33 a 83 token al secondo su Pascal, con kernel a uscita identica, più le note su cosa aiuta davvero su queste schede, sulle decisioni a un token e sull'addestramento completo in 8 GB.
- [bonsai2-ternary-pascal](https://github.com/ArtyomITA/bonsai2-ternary-pascal): Ternary Bonsai 2 9B il 51% più veloce sulla stessa scheda, a logit identici, e il kit per allenarci sopra un LoRA.
- [TernaryPilot v1](https://huggingface.co/adriandj3/TernaryPilot-v1-Computer-Browser-Use-LoRA): un LoRA per usare computer e browser con Ternary Bonsai, allenato sulla 1080.

## Crediti

Vergilius poggia sul lavoro di altri, e ne sono grato:

- **[Odysseus](https://github.com/odysseus-dev/odysseus)** (AGPL-3.0): l'assistente, la chat e il ciclo dell'agente.
- **[ShadowBroker](https://github.com/bigbodycobain/shadowbroker)** (AGPL-3.0): raccolta delle fonti, analisi e mappa.
- **[llama.cpp](https://github.com/ggml-org/llama.cpp)** (MIT) e **[llama-swap](https://github.com/mostlygeek/llama-swap)** (MIT): il motore che fa girare il modello e lo scambiatore che lo serve.
- **[Liquid AI](https://www.liquid.ai)**: LFM3-1.7B e LFM3-VL-2B, i modelli da cui è fuso Liquid Fusion VL 2B (LFM Open License v1.0).
- **[ChromaDB](https://github.com/chroma-core/chroma)** (Apache-2.0): memorie e documenti indicizzati.
- I dati aperti dietro la mappa: INGV, MeteoAlarm, il bollettino della Protezione Civile (CC BY 4.0, Dipartimento della Protezione Civile), GDELT, OpenSky, USGS, NASA FIRMS, KiwiSDR, OpenStreetMap contributors, e gli altri elencati con le loro licenze in `shadowbroker/DATA-ATTRIBUTION.md`.

L'elenco completo dei componenti e delle licenze è in [`NOTICE.md`](NOTICE.md).

## Come citarlo

Se Vergilius ti serve per il tuo lavoro, citalo:

```bibtex
@software{iancu2026vergilius,
  author = {Iancu, Adrian Ciprian},
  title  = {Vergilius: an OSINT emergency harness on Liquid Fusion VL 2B},
  year   = {2026},
  url    = {https://github.com/ArtyomITA/vergilius}
}
```

## Licenza

AGPL-3.0, come i due progetti che integra. In pratica: puoi usarlo, studiarlo, modificarlo e ridistribuirlo; se lo offri ad altri come servizio in rete, devi pubblicare le tue modifiche.

---

<div align="center">

Fatto da **Adrian Ciprian Iancu** · [GitHub](https://github.com/ArtyomITA) · [Hugging Face](https://huggingface.co/adriandj3) · [LinkedIn](https://www.linkedin.com/in/adrian-ciprian-iancu-a2a477391) · [YouTube](https://www.youtube.com/@artyomadriandj3) · [Instagram](https://www.instagram.com/artyomita) · [TikTok](https://www.tiktok.com/@artyomita) · [Sito](https://artyomita.github.io/)

[English](README.md)

</div>
