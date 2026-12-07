#!/usr/bin/env bash
# 6 dic sera: ripetizioni extra su m1/m7 (H10d, H11b) e H11c su m7 (cambia solo m7). Offline come le H11.
cd /d/assistenteeee || exit 1
PY=odysseus/venv/Scripts/python.exe; LOG=scripts/banco-vero/risultati/notte.log
echo "$(date '+%d/%m %H:%M:%S') INIZIO extra m1/m7" >> scripts/banco-vero/risultati/coda.log
BANCO_OFFLINE=1 $PY -X utf8 scripts/banco-vero/banco_vero.py H11c --casi m7 --rip 4 --par 2 >> $LOG 2>&1
BANCO_OFFLINE=1 $PY -X utf8 scripts/banco-vero/banco_vero.py H11b H10d --casi m1,m7 --rip 4 --par 2 >> $LOG 2>&1
echo "$(date '+%d/%m %H:%M:%S') FINE extra m1/m7 ($?)" >> scripts/banco-vero/risultati/coda.log
