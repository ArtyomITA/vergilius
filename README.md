# Vergilius

**Un assistente che vive sul tuo computer, legge il mondo e non chiede il permesso a nessuno.**

Di **Adrian Ciprian Iancu** · [GitHub](https://github.com/ArtyomITA) · [Hugging Face](https://huggingface.co/adriandj3) · [LinkedIn](https://www.linkedin.com/in/adrian-ciprian-iancu-a2a477391) · [sito](https://artyomita.github.io/)

Vergilius mette insieme tre cose che di solito stanno separate: un modello linguistico
che gira sulla tua scheda video, una raccolta di fonti aperte per capire cosa sta
succedendo nel mondo, e un'interfaccia che le tiene insieme. Nessuna chiave API verso
un fornitore di intelligenza artificiale, nessuna conversazione che esce dal computer,
nessun abbonamento.

È pensato per **macchine modeste**. Usa un solo modello per tutto: LFM3 1C, un fuso che ho
fatto da LFM3-1.7B e LFM3-VL-2B di Liquid AI. Scrive, usa gli strumenti, guarda lo schermo e
le immagini e clicca dove serve. Su una GeForce GTX 1080 del 2016 genera circa 81 token al
secondo e trova un elemento da cliccare in 2-4 secondi. Il fuso non è ancora pubblicato:
nel frattempo LFM3-VL-2B prende il suo posto con la stessa configurazione. Se hai una scheda
con 8 GB di memoria video, Vergilius gira.

---

## Cosa sa fare

**Capire cosa succede.** Notizie per soggetto e per luogo, mercati, contratti militari,
movimenti degli insider, mappe, archivio storico degli eventi. Le fonti sono aperte e
interrogabili: l'assistente le chiama da solo quando la domanda lo richiede.

**Lavorare sul tuo computer.** File, terminale, browser, documenti, note, calendario,
attività programmate. Con il modello di visione può leggere lo schermo.

**Ricordare.** Memorie, documenti indicizzati, procedure che impara e riusa.

**Dire quando non sa.** Questa parte è costata più lavoro di tutte le altre: un modello
piccolo, se non ha il dato, tende a inventarlo con sicurezza. Vergilius controlla che i
numeri e i nomi nella risposta compaiano davvero nei risultati degli strumenti, e se non
ci sono rilancia la risposta chiedendo di dirlo apertamente. Misurato: le cifre non
supportate scendono da 3 turni su 35 a 1 su 36.

---

## Come si avvia

Serve Windows con Python 3.12, Node.js, e una GPU NVIDIA con almeno 8 GB (funziona anche
solo su CPU, più lentamente).

```
git clone --recursive https://github.com/ArtyomITA/vergilius.git
cd vergilius
python scripts/scarica-modelli.py      # ~4,2 GB, una volta sola
copy llama-swap\config.example.yaml llama-swap\config.yaml
AVVIA-VERGILIUS.bat                    # doppio click
```

`--recursive` serve perché Odysseus e ShadowBroker sono due progetti a parte, collegati come
submodule (se l'hai dimenticato: `git submodule update --init`). In `llama-swap\config.yaml`
sostituisci `<VERGILIUS>` con la cartella in cui hai clonato il progetto, e metti in
`llama\` la release di llama.cpp per la tua scheda (su GPU NVIDIA vecchie: CUDA 12.4).

Si apre una pagina con quattro profili. Scegli quello che ti serve:

| profilo | cosa accende |
|---|---|
| **ShadowBroker** | solo la parte di raccolta e analisi delle fonti |
| **Vergilius Chat** | solo l'assistente, senza le fonti |
| **Lite** | assistente + fonti, senza voce e avatar |
| **Full** | tutto, compresi voce e avatar |

Al primo accesso l'utente è `admin` con password `admin`: te lo ricorda la schermata di
login, e puoi cambiarla dalle impostazioni.

---

## Com'è fatto

```
    AVVIA-VERGILIUS.bat
            │
     boot/  ├── pagina dei profili (porta 7001)
            │
            ├── llama-swap ──── llama.cpp ──── il modello sulla GPU
            │                                  (LFM3 1C: testo, strumenti e vista)
            ├── ChromaDB ────── memorie e documenti indicizzati
            │
            ├── odysseus/ ───── l'assistente: chat, strumenti, agente (porta 7000)
            │
            └── shadowbroker/ ─ le fonti: raccolta, analisi, mappa (porta 3000)
```

Due progetti indipendenti, entrambi sotto licenza AGPL-3.0, che Vergilius integra e
avvia insieme:

- **[Odysseus](https://github.com/odysseus-dev/odysseus)**: l'assistente
- **[ShadowBroker](https://github.com/bigbodycobain/shadowbroker)**: l'intelligence

---

## Le impostazioni

Due file, separati apposta:

- **`vergilius.env`**: scelte che valgono su qualsiasi macchina: quanto può ragionare
  il modello prima di chiamare uno strumento, come viene riusata la cache della
  conversazione, le regole contro le risposte inventate. Ogni riga ha in commento la
  misura che la giustifica.
- **`vergilius-hardware.env`**: scelte tarate su una GPU precisa (nel repository c'è
  il profilo di una GTX 1080). Se hai un'altra scheda, cancellalo: il programma funziona
  lo stesso, e quelle righe le ritari quando vuoi.

Chi vuole andare a fondo: `scripts/vergilius-binario-pascal.ps1` accende i grafi CUDA
sulle schede Pascal, che llama.cpp tiene spenti per una regressione misurata nel 2024 su
un tipo di modello diverso. Sulla nostra architettura valgono il 40% di velocità in più,
con risposte identiche carattere per carattere ([PR
ggml-org/llama.cpp#27721](https://github.com/ggml-org/llama.cpp/pull/27721)).

---

## Ricerca nata da Vergilius

Per far girare bene un assistente su una GTX 1080 ho dovuto misurare e scrivere parecchie cose. Quelle utili anche ad altri le ho pubblicate a parte, in inglese:

- [minicpm5-kernel-pascal](https://github.com/ArtyomITA/minicpm5-kernel-pascal): MiniCPM5-2B da 33 a 83 token al secondo su Pascal, con kernel a uscita identica, più le note su cosa aiuta davvero su queste schede, sulle decisioni a un token e sull'addestramento completo in 8 GB.
- [bonsai2-ternary-pascal](https://github.com/ArtyomITA/bonsai2-ternary-pascal): Ternary Bonsai 2 9B il 51% più veloce sulla stessa scheda, a logit identici, e il kit per allenarci sopra un LoRA.
- [TernaryPilot v1](https://huggingface.co/adriandj3/TernaryPilot-v1-Computer-Browser-Use-LoRA): un LoRA per usare computer e browser con Ternary Bonsai, allenato sulla 1080.

---

## Licenza

AGPL-3.0, come i due progetti che integra. In pratica: puoi usarlo, studiarlo,
modificarlo e ridistribuirlo; se lo offri ad altri come servizio in rete, devi
pubblicare le tue modifiche.
