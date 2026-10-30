"""Prova del trim RAM del boot senza modello: due finti "llama-server.exe" (python rinominato), uno -ngl 99 e uno -ngl 19.
Uso: python scripts/leggero/test_trim_boot.py   (exit 0 = ok)"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "boot"))
import vergilius_boot as b  # noqa: E402

assert b._ngl("llama-server.exe -m x.gguf -ngl 99 -c 1") == 99
assert b._ngl("llama-server.exe --n-gpu-layers=999") == 999
assert b._ngl("llama-server.exe -t 4 -ngl 19") == 19 and b._ngl("llama-server.exe") == 0

d = Path(tempfile.mkdtemp())
exe = d / "llama-server.exe"
shutil.copy(sys.executable, exe)
env = {**os.environ, "PYTHONHOME": sys.base_prefix}
dormi = "import time;time.sleep(40)"
p99 = subprocess.Popen([str(exe), "-c", dormi, "-ngl", "99"], env=env)
p19 = subprocess.Popen([str(exe), "-c", dormi, "-ngl", "19"], env=env)
try:
    time.sleep(2)
    t = time.perf_counter()
    pids = b._pid_llama_gpu()
    t1 = time.perf_counter() - t
    assert p99.pid in pids and p19.pid not in pids, (pids, p99.pid, p19.pid)
    t = time.perf_counter()
    assert b._pid_llama_gpu() == pids  # seconda chiamata: solo tasklist, nessun PowerShell
    t2 = time.perf_counter() - t
    assert b._trim_ws(p99.pid) and b._ws_mb(p99.pid) >= 0
    print(f"ok: gpu={pids} prima {t1:.2f}s seconda {t2:.2f}s")
finally:
    for p in (p99, p19):
        p.kill()
    time.sleep(0.5)
    shutil.rmtree(d, ignore_errors=True)
