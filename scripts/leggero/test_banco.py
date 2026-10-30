"""Prove senza server di banco.py: lock atomico, lock scaduto, CPU dei soli pid comuni, commit nel campione.
Uso: python scripts/leggero/test_banco.py (exit 0 = ok). Usa un lock temporaneo, mai quello vero."""
import json
import os
import tempfile
import threading
from pathlib import Path

import banco

banco.LOCK = Path(tempfile.mkdtemp()) / "t.lock"

assert banco.lock("A", os.getpid()) is True
assert banco.lock("A", os.getpid()) is False  # mio: non lo ricreo
try:
    banco.lock("B", os.getpid())
    raise AssertionError("B doveva essere rifiutato")
except SystemExit:
    pass
banco.unlock("A")
assert not banco.LOCK.exists()

banco.LOCK.write_text(json.dumps({"chi": "C", "pid": 999999, "ts": "00:00:00"}))  # pid morto = scaduto
assert banco.lock("B", os.getpid()) is True
banco.unlock("B")

vinti = []  # gara: 8 thread prendono insieme, ne vince uno solo
def prendi(i):
    try:
        if banco.lock(f"T{i}", os.getpid()):
            vinti.append(i)
    except SystemExit:
        pass
ts = [threading.Thread(target=prendi, args=(i,)) for i in range(8)]
[t.start() for t in ts]; [t.join() for t in ts]
assert len(vinti) == 1, vinti
banco.unlock(f"T{vinti[0]}")

c0 = {"procs": [{"pid": 1, "cpu_s": 10.0}, {"pid": 2, "cpu_s": 5.0}]}
c1 = {"procs": [{"pid": 1, "cpu_s": 11.5}, {"pid": 3, "cpu_s": 99.0}]}  # 2 morto, 3 nato: contano solo i comuni
assert banco.delta_cpu(c0, c1) == 1.5

c = banco.campione([os.getpid()])
assert c["commit_mb"] >= c["priv_mb"] > 0 and c["procs"][0]["commit_mb"] > 0
print("ok")
