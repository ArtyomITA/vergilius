#!/usr/bin/env bash
# Banco vero, raffreddamento (6 dic 2026, richiesta di Adrian): ogni ~45 minuti pausa di 5 minuti.
# Pausa = cartella catture spostata: le domande in volo finiscono e si salvano, le nuove non partono; poi GPU ferma
# 5 minuti, si rimette la cartella e il banco riparte dai file. Uso: bash raffredda.sh <varianti> <segno della run in corso>
# es.  bash raffredda.sh "P6 V0L" FINE-G2B
cd /d/assistenteeee/scripts/banco-vero || exit 1
VAR="$1"; CORRENTE="$2"; R=risultati; LOG=$R/giro2.log; OGNI=${OGNI:-2700}; PAUSA=${PAUSA:-300}
PY=/d/assistenteeee/odysseus/venv/Scripts/python.exe
temp() { nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader; }
fatto() {  # tutte le varianti a 38 righe (19 casi x 2 ripetizioni)
  for v in $VAR; do [ "$(cat $R/$v.jsonl 2>/dev/null | wc -l)" -ge 38 ] || return 1; done; return 0; }
finita() { grep -q "^$CORRENTE " "$LOG"; }
n=0
while true; do
  for _ in $(seq 1 $((OGNI / 10))); do sleep 10; finita && break; done
  if finita && fatto; then echo "banco finito $(date +%H:%M:%S)" >> $R/pausa.log; break; fi
  mv catture catture-pausa
  until finita; do sleep 10; done
  echo "GPU ferma da $(date +%H:%M:%S), $(temp) gradi" >> $R/pausa.log
  sleep "$PAUSA"
  echo "fine pausa $(date +%H:%M:%S), $(temp) gradi" >> $R/pausa.log
  mv catture-pausa catture
  if fatto; then echo "banco finito $(date +%H:%M:%S)" >> $R/pausa.log; break; fi
  n=$((n + 1)); CORRENTE="FINE-C$n"
  ( cd /d/assistenteeee && $PY -X utf8 scripts/banco-vero/banco_vero.py $VAR --rip 2 --par 2 >> scripts/banco-vero/$LOG 2>&1
    echo "FINE-C$n $?" >> scripts/banco-vero/$LOG ) &
done
