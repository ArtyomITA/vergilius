#!/usr/bin/env bash
# Banco vero, coda della notte (6 dic 2026). Legge i lavori da coda.txt, una riga = "VARIANTI|RIP[|CASI]" (es. "V0 P6|3",
# "H12a|2|w1,w2": solo quelle domande),
# e li esegue uno dopo l'altro a 2 domande insieme. Righe aggiunte mentre gira vengono prese. Raffreddamento chiesto
# da Adrian: ogni ~45 minuti pausa di 5 (cartella catture spostata: le domande in volo finiscono e si salvano).
# Stato in risultati/coda.log. Fermare: creare il file STOP accanto a questo script.
cd /d/assistenteeee/scripts/banco-vero || exit 1
R=risultati; LOG=$R/notte.log; OGNI=${OGNI:-2700}; PAUSA=${PAUSA:-300}; N_CASI=$(grep -c 'dict(id=' casi.py)
PY=/d/assistenteeee/odysseus/venv/Scripts/python.exe
temp() { nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader; }
scrivi() { echo "$(date '+%d/%m %H:%M:%S') $*" >> $R/coda.log; }
fatto() {  # $1 varianti, $2 ripetizioni (con CAS, terzo campo della riga: solo quelle domande)
  for v in $1; do
    if [ -n "$CAS" ]; then
      fatte=$(grep -cE "\"id\": \"($(echo "$CAS" | tr ',' '|'))\"" "$R/$v.jsonl" 2>/dev/null)
      [ "${fatte:-0}" -ge $(( $(echo "$CAS" | tr ',' '\n' | wc -l) * $2 )) ] || return 1
    else
      [ "$(cat "$R/$v.jsonl" 2>/dev/null | wc -l)" -ge $((N_CASI * $2)) ] || return 1
    fi
  done; return 0; }
lancia() {  # $1 varianti, $2 rip, $3 segno
  ( cd /d/assistenteeee && $PY -X utf8 scripts/banco-vero/banco_vero.py $1 --rip $2 ${CAS:+--casi $CAS} --par 2 >> scripts/banco-vero/$LOG 2>&1
    echo "$3 $?" >> scripts/banco-vero/$LOG ) & }
finita() { grep -q "^$1 " "$LOG"; }
i=0; ultimo_raffreddamento=$(date +%s); n=0
while [ ! -f STOP ]; do
  riga=$(grep -v '^\s*#' coda.txt 2>/dev/null | grep -v '^\s*$' | sed -n "$((i + 1))p")
  if [ -z "$riga" ]; then sleep 30; continue; fi
  IFS='|' read -r VAR RIP CAS <<< "$riga"
  scrivi "INIZIO lavoro $((i + 1)): $VAR rip $RIP${CAS:+ casi $CAS}"
  vuoti=0
  righe() { cat $(for v in $VAR; do echo "$R/$v.jsonl"; done) 2>/dev/null | wc -l; }
  until fatto "$VAR" "$RIP" || [ -f STOP ]; do
    prima=$(righe)
    if [ "$vuoti" -ge 3 ]; then scrivi "SALTATO lavoro $((i + 1)): 3 avvii senza righe nuove (vedi $LOG)"; break; fi
    # segno unico per avvio: prima un FINE-N1 di un avvio vecchio contava subito come finito (due banchi insieme)
    n=$((n + 1)); SEGNO="FINE-$$-$n"; lancia "$VAR" "$RIP" "$SEGNO"
    while ! finita "$SEGNO"; do
      sleep 10
      if [ $(( $(date +%s) - ultimo_raffreddamento )) -ge $OGNI ]; then
        mv catture catture-pausa
        until finita "$SEGNO"; do sleep 10; done
        scrivi "pausa: GPU ferma, $(temp) gradi"; sleep "$PAUSA"; scrivi "fine pausa, $(temp) gradi"
        mv catture-pausa catture; ultimo_raffreddamento=$(date +%s)
      fi
    done
    [ "$(righe)" -gt "$prima" ] && vuoti=0 || vuoti=$((vuoti + 1))
  done
  scrivi "FINE lavoro $((i + 1)): $VAR rip $RIP"
  i=$((i + 1))
done
scrivi "coda fermata (STOP)"
