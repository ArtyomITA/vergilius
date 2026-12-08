"""Verifica (6 dic 2026): odysseus/src/harness_v7.py produce ESATTAMENTE il payload delle varianti del banco
(varianti_vero.trasforma) su tutte le catture. Simula il percorso di Odysseus: lista fissa in agent_loop (se
'strumenti'), poi harness_v7.trasforma in llm_core con la domanda ricavata dai messaggi.
Uso: odysseus\\venv\\Scripts\\python.exe -X utf8 scripts\\banco-vero\\verifica_v7.py"""
import json
import os
import sys
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))
ODY = os.environ.get("ODY_SRC", "D:/assistenteeee/odysseus")  # ODY_SRC = un worktree da provare prima del merge
sys.path.insert(0, ODY)
os.chdir(ODY)
import src.agent_tools  # noqa: E402,F401
from src import harness_v7 as v7  # noqa: E402
from casi import CASI  # noqa: E402
from varianti_vero import VARIANTI, trasforma, carica_cattura  # noqa: E402

CHIAVI = ("messages", "tools", "tool_choice", "max_tokens")
errori = 0
VARS = ("H1", "H2", "H3", "H5", "H6", "H7", "H8", "H9", "H10", "H10b", "H10c", "H10d", "H11a", "H11b", "H11c", "H12a", "H12b",
        "H12c", "H12d", "H13a", "H13b", "H13c", "H13d", "H13e", "H13f", "H13f_i2")
for var in VARS:
    fl = VARIANTI[var]
    os.environ["VERGILIUS_HARNESS"] = "v7"
    os.environ["VERGILIUS_HARNESS_V7"] = ",".join(sorted(fl))
    for c in CASI:
        if not (QUI / "catture" / f"{c.get('cattura', c['id'])}.json").exists():
            continue
        p = carica_cattura(c)
        atteso = trasforma(p, c, fl)
        q = json.loads(json.dumps(p))
        if "strumenti" in fl:
            q["tools"] = v7.strumenti_fissi(domanda=c["domanda"])  # come agent_loop (domanda=_last_user, 7 dic)
        dom = v7.domanda_del_turno(q["messages"])
        ottenuto = v7.trasforma(q, dom, fl)
        diversi = [k for k in CHIAVI if json.dumps(atteso.get(k), ensure_ascii=False) != json.dumps(ottenuto.get(k), ensure_ascii=False)]
        if dom != c["domanda"]:
            diversi.append(f"domanda estratta {dom!r}")
        if diversi:
            errori += 1
            print(var, c["id"], "DIVERSO:", diversi)
        # idempotenza: Odysseus applica la trasformazione a ogni giro
        due = v7.trasforma(ottenuto, v7.domanda_del_turno(ottenuto["messages"]), fl)
        if json.dumps(due, ensure_ascii=False) != json.dumps(ottenuto, ensure_ascii=False):
            errori += 1
            print(var, c["id"], "NON IDEMPOTENTE")
print("differenze:", errori, "su", len(VARS) * len(CASI), "casi x variante")
