# Da fare quando Adrian libera la GPU (preparato il 6 dic sera, GPU in pausa)

Tutto il codice è pronto e controllato senza GPU: verifica_v7 dà 0 differenze su 1062, le prove del codice H12 vanno,
e le attese nuove passano 11 prove con chiamate finte. Restano da fare solo i passi che usano il modello.

1. **Catture delle 10 domande nuove** (w1-w5 meteo, h1-h5 "mostra solo X"). Lo script fa tutto: carica il modello,
   accende la modalità cattura, cattura, porta max_tokens a 32768 e rimette Odysseus normale anche se c'è un errore.

       odysseus\venv\Scripts\python.exe -X utf8 scripts\banco-vero\cattura_completa.py --casi w1,w2,w3,w4,w5,h1,h2,h3,h4,h5

   Poi `verifica_v7.py` deve dare ancora 0 differenze.

2. **Fase A del banco**: `coda.txt` è già pronta (H11c, H12a, H12b, H12c solo sulle 10 domande nuove, 2 ripetizioni,
   circa 30-40 minuti). Togliere `STOP`, poi lanciare la coda staccata, con la pausa di 5 minuti ogni 30:

       Start-Process 'C:\Program Files\Git\bin\bash.exe' -ArgumentList '-lc "cd /d/assistenteeee/scripts/banco-vero && OGNI=1800 PAUSA=300 exec bash coda.sh"' -WindowStyle Hidden

   Analisi: `analisi_vero.py H11c H12a H12b H12c --rif H11c`. Per ogni domanda guardare anche COSA fa il modello
   (meteo: get_weather, web oppure solo parole; mappa: livelli oppure evidenzia), non solo ok/no.

3. **Verifica di finanza via Odysseus** con H11c (quella attiva), 17 domande, circa 15 minuti:

       odysseus\venv\Scripts\python.exe -X utf8 scripts\prova_modello_finanza.py --odysseus > scripts\banco-vero\risultati\finanza-odysseus-h11c.log

4. **Fase B** solo per la variante che vince la fase A: le 59 domande per 2 (circa 45 minuti), per vedere che non
   peggiori altrove (H12a cambia la lista di ogni domanda, H12b e H12c cambiano una frase del system).

5. **Integrazione** solo se la fase B regge.
   - meteo/meteo2: in agent_loop, `_weather_tool_relevant` mette get_weather fra i disabled_tools quando la domanda
     non ha parole inglesi di meteo. Va tolto quando meteo o meteo2 sono accesi, altrimenti strumenti_fissi lo
     scarta e Odysseus blocca la chiamata. Fare backup, la modifica, e il controllo del Sonnet.
   - Poi le attese di prova_modello_finanza decise con Adrian, e le prove dal vivo (e2e, 21 domande sicure,
     finanza --odysseus).
