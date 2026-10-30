r"""Banco di misura comune della stanza 22 (Vergilius leggero).

Solo stdlib, Windows. Nessuna GPU, nessun modello. Uso: python banco.py <comando> ...

  fake              finto server modello (OpenAI + llama-swap + llama.cpp) su porta di prova, log arrivi
  misura-processo   avvia un comando, misura tempo al pronto + RAM privata + CPU a riposo, spegne per PID
  scenario          chroma + Odysseus su porte di prova col finto modello, ordine come il boot (tempo al pronto, RAM, CPU)
  prepara-dati      copia odysseus/data (e chroma-data) in una cartella di prova, ripunta il modello al finto server
  stato             processi del progetto in ascolto e RAM libera (sola lettura)
  lock / unlock     banco.lock: una misura alla volta su tutta la macchina

Misure: RAM = working set PRIVATO (stesso numero di Get-CimInstance WorkingSetPrivate), sommato sull'albero di PID
del comando avviato. CPU = secondi di CPU dell'albero / secondi di orologio. Il tempo al pronto parte da Popen.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as w
import json
import os
import shutil
import socket
import sqlite3
import statistics
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

LAB = Path(os.environ.get("LEGGERO_LAB", "E:/vergilius-lab/leggero"))
LOCK = LAB / "banco.lock"
OUT = LAB / "banco-out"

# ---------------------------------------------------------------- Windows: RAM, CPU, albero
_k = ctypes.WinDLL("kernel32", use_last_error=True)
_k.OpenProcess.restype = w.HANDLE
_k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
_k.CloseHandle.argtypes = [w.HANDLE]
_PQI, _PVM_READ = 0x1000, 0x0010


class _PMC2(ctypes.Structure):
    _fields_ = [("cb", w.DWORD), ("PageFaultCount", w.DWORD)] + [
        (n, ctypes.c_size_t) for n in (
            "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
            "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage",
            "PrivateUsage", "PrivateWorkingSetSize", "SharedCommitUsage")]


class _PE32(ctypes.Structure):
    _fields_ = [("dwSize", w.DWORD), ("cntUsage", w.DWORD), ("th32ProcessID", w.DWORD),
                ("th32DefaultHeapID", ctypes.c_void_p), ("th32ModuleID", w.DWORD), ("cntThreads", w.DWORD),
                ("th32ParentProcessID", w.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", w.DWORD),
                ("szExeFile", ctypes.c_wchar * 260)]


def tutti_processi() -> dict[int, tuple[int, str]]:
    """pid -> (ppid, nome exe)."""
    _k.CreateToolhelp32Snapshot.restype = w.HANDLE
    snap = _k.CreateToolhelp32Snapshot(0x2, 0)
    out: dict[int, tuple[int, str]] = {}
    pe = _PE32()
    pe.dwSize = ctypes.sizeof(pe)
    ok = _k.Process32FirstW(snap, ctypes.byref(pe))
    while ok:
        out[pe.th32ProcessID] = (pe.th32ParentProcessID, pe.szExeFile)
        ok = _k.Process32NextW(snap, ctypes.byref(pe))
    _k.CloseHandle(snap)
    return out


def albero(radici: list[int], procs: dict[int, tuple[int, str]] | None = None) -> list[int]:
    procs = procs or tutti_processi()
    figli: dict[int, list[int]] = {}
    for pid, (pp, _) in procs.items():
        figli.setdefault(pp, []).append(pid)
    res, coda = [], [p for p in radici if p in procs]
    while coda:
        p = coda.pop()
        if p in res:
            continue
        res.append(p)
        coda.extend(figli.get(p, []))
    return res


def ram_cpu(pid: int) -> tuple[float, float, float] | None:
    """(working set privato MB, working set MB, CPU secondi) o None se non apribile."""
    r = _ram_cpu_commit(pid)
    return r[:3] if r else None


def _ram_cpu_commit(pid: int) -> tuple[float, float, float, float] | None:
    """Come ram_cpu + commit privato MB (PrivateUsage): non cala se Windows trimma il working set sotto pressione."""
    h = _k.OpenProcess(_PQI | _PVM_READ, False, pid)
    if not h:
        return None
    try:
        m = _PMC2()
        m.cb = ctypes.sizeof(m)
        if not _k.K32GetProcessMemoryInfo(h, ctypes.byref(m), m.cb):
            return None
        ft = [w.FILETIME() for _ in range(4)]
        _k.GetProcessTimes(h, *[ctypes.byref(f) for f in ft])
        t = sum((f.dwHighDateTime << 32 | f.dwLowDateTime) for f in ft[2:]) / 1e7
        return m.PrivateWorkingSetSize / 2 ** 20, m.WorkingSetSize / 2 ** 20, t, m.PrivateUsage / 2 ** 20
    finally:
        _k.CloseHandle(h)


def campione(radici: list[int]) -> dict:
    procs = tutti_processi()
    righe = []
    for pid in albero(radici, procs):
        r = _ram_cpu_commit(pid)
        if r:
            righe.append({"pid": pid, "nome": procs[pid][1], "priv_mb": round(r[0], 1), "ws_mb": round(r[1], 1),
                          "cpu_s": round(r[2], 2), "commit_mb": round(r[3], 1)})
    return {"t": time.perf_counter(), "priv_mb": round(sum(x["priv_mb"] for x in righe), 1),
            "ws_mb": round(sum(x["ws_mb"] for x in righe), 1), "cpu_s": sum(x["cpu_s"] for x in righe),
            "commit_mb": round(sum(x["commit_mb"] for x in righe), 1), "procs": righe}


def delta_cpu(c0: dict, c1: dict) -> float:
    """CPU fra due campioni solo dei pid presenti in entrambi: un figlio morto o nato nel riposo non falsa il dato."""
    a = {p["pid"]: p["cpu_s"] for p in c0["procs"]}
    return sum(p["cpu_s"] - a[p["pid"]] for p in c1["procs"] if p["pid"] in a)


def cmdlines(pids: list[int], nati: dict | None = None) -> dict[int, str]:
    """Riga di comando (troncata) dei pid dati, una chiamata CIM; serve a capire quale figlio e' quale.
    Se `nati` e' un dict ci scrive pid -> secondi epoch di creazione (per la linea del tempo dei figli)."""
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "Get-CimInstance Win32_Process | Select-Object ProcessId,CommandLine,"
                              "@{n='N';e={([DateTimeOffset]$_.CreationDate).ToUnixTimeMilliseconds()}} | ConvertTo-Json -Compress"],
                             capture_output=True, text=True, timeout=60).stdout
        righe = [r for r in json.loads(out) if r["ProcessId"] in pids]
        if nati is not None:
            nati.update({r["ProcessId"]: r["N"] / 1000 for r in righe if r.get("N")})
        return {r["ProcessId"]: (r["CommandLine"] or "")[:160] for r in righe}
    except Exception:
        return {}


class _MSE(ctypes.Structure):
    _fields_ = [("dwLength", w.DWORD), ("dwMemoryLoad", w.DWORD)] + [(n, ctypes.c_ulonglong) for n in (
        "ullTotalPhys", "ullAvailPhys", "ullTotalPageFile", "ullAvailPageFile", "ullTotalVirtual",
        "ullAvailVirtual", "ullAvailExtendedVirtual")]


def ram_libera_mb() -> int:
    m = _MSE()
    m.dwLength = ctypes.sizeof(m)
    _k.GlobalMemoryStatusEx(ctypes.byref(m))
    return int(m.ullAvailPhys / 2 ** 20)


# ---------------------------------------------------------------- lock: una misura alla volta
def _vivo(pid: int) -> bool:
    return pid in tutti_processi()


def lock(chi: str, pid: int = 0) -> bool:
    """True se l'ho creato io ora. pid=0: lock manuale (comando `lock`), vale finche' non fai `unlock`."""
    LAB.mkdir(parents=True, exist_ok=True)
    if LOCK.exists():
        try:
            d = json.loads(LOCK.read_text(encoding="utf-8"))
        except Exception:
            d = {}
        mio = d.get("chi") == chi
        if not mio and (d.get("pid") == 0 or _vivo(int(d.get("pid") or 0))):
            raise SystemExit(f"banco.lock tenuto da {d.get('chi')} dalle {d.get('ts')}: aspetta il suo task BANCO")
        if mio:
            return False
        LOCK.unlink(missing_ok=True)  # scaduto: il suo pid e' morto
    try:
        with open(LOCK, "x", encoding="utf-8") as f:  # "x" = atomico: due take insieme, vince uno solo
            f.write(json.dumps({"chi": chi, "pid": pid, "ts": time.strftime("%H:%M:%S")}))
    except FileExistsError:
        raise SystemExit("banco.lock appena preso da un altro: aspetta il suo task BANCO")
    return True


def unlock(chi: str) -> None:
    if LOCK.exists():
        d = json.loads(LOCK.read_text(encoding="utf-8") or "{}")
        if d.get("chi") == chi:
            LOCK.unlink()
        else:
            raise SystemExit(f"banco.lock e' di {d.get('chi')}, non tuo")


# ---------------------------------------------------------------- pronto
def pronto_http(url: str, cond: str | None = None) -> bool:
    try:
        with urlopen(url, timeout=1.0) as r:
            if r.status != 200:
                return False
            if not cond:
                return True
            return cond in r.read().decode("utf-8", "replace")
    except Exception:
        return False


def pronto_porta(porta: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", porta), timeout=0.3):
            return True
    except OSError:
        return False


def porte_progetto_aperte() -> list[int]:
    return [p for p in (7000, 7001, 8000, 3000, 8012, 8013, 8014, 8095, 8100, 8787) if pronto_porta(p)]


# ---------------------------------------------------------------- misura-processo
def kill_albero(pid: int) -> None:
    subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True, timeout=30,
                   creationflags=0x08000000)


def misura_processo(a) -> dict:
    env = os.environ.copy()
    for kv in a.env or []:
        k, _, v = kv.partition("=")
        env[k] = v
    cmd = a.cmd if isinstance(a.cmd, list) else json.loads(a.cmd)  # lista JSON: nessun problema di virgolette
    OUT.mkdir(parents=True, exist_ok=True)
    log = open(OUT / f"{a.nome}.log", "wb")
    libera0 = ram_libera_mb()
    t0 = time.perf_counter()
    mcp = ev_mcp = None
    if a.pronto_mcp:  # server MCP stdio: pronto = risposta a initialize (come fa Odysseus)
        mcp, ev_mcp = subprocess.PIPE, threading.Event()
    p = subprocess.Popen(cmd, cwd=a.cwd, env=env, stdin=mcp, stdout=mcp or log, stderr=log if mcp else subprocess.STDOUT,
                         creationflags=0x08000000 | 0x00000200)
    pid = p.pid
    if mcp:
        t_tools = []  # secondi alla risposta tools/list, chiesta subito dopo initialize (come mcp_manager)

        def _leggi():
            for riga in p.stdout:
                log.write(riga)
                r = riga.replace(b" ", b"")
                if b'"id":1' in r:
                    ev_mcp.set()
                    p.stdin.write(b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n'
                                  b'{"jsonrpc":"2.0","id":2,"method":"tools/list"}\n')
                    p.stdin.flush()
                elif b'"id":2' in r:
                    t_tools.append(round(time.perf_counter() - t0, 2))
        threading.Thread(target=_leggi, daemon=True).start()
        p.stdin.write(b'{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05",'
                      b'"capabilities":{},"clientInfo":{"name":"banco","version":"0"}}}\n')
        p.stdin.flush()
    picco = 0.0
    t_pronto = None
    fine = t0 + a.timeout
    try:
        while time.perf_counter() < fine:
            if p.poll() is not None:
                raise SystemExit(f"{a.nome}: uscito con codice {p.returncode} prima del pronto (log {OUT / (a.nome + '.log')})")
            picco = max(picco, campione([pid])["priv_mb"])
            ok = ev_mcp.is_set() if mcp else pronto_http(a.pronto_url, a.pronto_testo) if a.pronto_url else pronto_porta(a.pronto_porta)
            if ok:
                t_pronto = time.perf_counter() - t0
                break
            time.sleep(0.1)
        if t_pronto is None:
            raise SystemExit(f"{a.nome}: non pronto in {a.timeout}s")
        al_pronto = campione([pid])
        # riposo: campioni ogni `passo` secondi per `riposo` secondi; i primi `scarto` s non contano (assestamento)
        camp = [al_pronto]
        t_rip = time.perf_counter()
        while time.perf_counter() - t_rip < a.riposo:
            time.sleep(a.passo)
            camp.append(campione([pid]))
            picco = max(picco, camp[-1]["priv_mb"])
        utili = [c for c in camp if c["t"] - t_rip >= a.scarto] or camp[-2:]
        d_cpu = delta_cpu(utili[0], utili[-1])
        d_t = utili[-1]["t"] - utili[0]["t"]
        cm = cmdlines([x["pid"] for x in utili[-1]["procs"]])
        res = {
            "nome": a.nome, "cmd": cmd, "cwd": a.cwd,
            "t_pronto_s": round(t_pronto, 2),
            **({"t_tools_list_s": t_tools[0] if t_tools else None} if mcp else {}),
            "ram_priv_mb_al_pronto": al_pronto["priv_mb"],
            "ram_priv_mb_riposo_mediana": round(statistics.median(c["priv_mb"] for c in utili), 1),
            "commit_mb_riposo_mediana": round(statistics.median(c["commit_mb"] for c in utili), 1),
            "ram_priv_mb_picco": round(picco, 1),
            "ws_mb_riposo": utili[-1]["ws_mb"],
            "cpu_riposo_pct_di_un_core": round(100 * d_cpu / d_t, 2) if d_t > 0 else None,
            "finestra_riposo_s": round(d_t, 1),
            "processi": [{**{k: x[k] for k in ("pid", "nome", "priv_mb")}, "cmd": cm.get(x["pid"], "")}
                         for x in utili[-1]["procs"]],
            "ram_libera_mb_prima": libera0, "ram_libera_mb_dopo": ram_libera_mb(),
        }
    finally:
        kill_albero(pid)
        log.close()
    (OUT / f"{a.nome}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


# ---------------------------------------------------------------- scenario: pezzi insieme, come il boot
ROOT_PRINCIPALE = Path("D:/assistenteeee")  # sola lettura: venv, env, binari


def _env_file(nome: str) -> dict:
    out = {}
    f = ROOT_PRINCIPALE / nome
    if f.exists():
        for riga in f.read_text(encoding="utf-8", errors="replace").splitlines():
            riga = riga.strip()
            if riga and not riga.startswith("#") and "=" in riga:
                k, _, v = riga.partition("=")
                out[k.strip()] = v.strip()
    return out


def impostazioni_odysseus() -> dict:
    """Stesse regole di boot/vergilius_boot.py::_impostazioni_odysseus (env di sistema vince)."""
    v = _env_file("vergilius.env")
    v.update(_env_file("vergilius-hardware.env"))
    modello = (os.environ.get("VERGILIUS_MODELLO") or v.get("VERGILIUS_MODELLO") or "").strip().lower()
    if modello:
        v.update(_env_file(f"vergilius-{modello}.env"))
    return {k: x for k, x in v.items() if k not in os.environ}


def _spawn(nome: str, cmd: list[str], cwd: str, env: dict) -> subprocess.Popen:
    OUT.mkdir(parents=True, exist_ok=True)
    return subprocess.Popen(cmd, cwd=cwd, env=env, stdout=open(OUT / f"scenario-{nome}.log", "wb"),
                            stderr=subprocess.STDOUT, creationflags=0x08000000 | 0x00000200)


def _guardia(a) -> None:
    soglia = getattr(a, "abort_libera_mb", 0)  # macchina condivisa: sotto soglia si abortisce, nessuna paginazione per gli altri
    if soglia and ram_libera_mb() < soglia:
        raise SystemExit(f"RAM libera sotto {soglia} MB: scenario abortito")


def _sonda(nome: str, a) -> bool:
    """Un giro di sonda del pronto di un componente dello scenario."""
    if nome == "chroma":
        return pronto_porta(a.porta_chroma)
    if nome == "sb-backend":
        return pronto_http(f"http://127.0.0.1:{a.porta_sb_back}/api/health")
    if nome == "sb-frontend":
        return pronto_porta(a.porta_sb_front)
    return pronto_http(f"http://127.0.0.1:{a.porta_odysseus}/api/startup-profile-status", '"ready":true')


def scenario(a) -> dict:
    """Chroma + Odysseus (profilo vergilius-chat) su porte di prova, finto modello in-process.
    Ordine come il boot: chroma, attesa porta, poi Odysseus. --parallelo: Odysseus subito dopo chroma, senza attesa."""
    sb = bool(getattr(a, "sb_backend_dir", None))  # stack vero: ShadowBroker backend + frontend davanti, come il boot
    porte = [a.porta_odysseus, a.porta_chroma, a.porta_fake] + ([a.porta_sb_back, a.porta_sb_front] if sb else [])
    for p in porte:
        if pronto_porta(p):
            raise SystemExit(f"porta di prova {p} gia' occupata")
    if getattr(a, "min_libera_mb", 0) and ram_libera_mb() < a.min_libera_mb:
        raise SystemExit(f"RAM libera {ram_libera_mb()} MB sotto la soglia {a.min_libera_mb}: non parto")
    creato = lock(a.chi, os.getpid())
    srv = fake(a.porta_fake, OUT / "scenario-fake.jsonl")
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ody_dir = Path(a.odysseus_dir)
    env_c = os.environ.copy()
    env_o = os.environ.copy()
    env_o.update(impostazioni_odysseus())
    env_o.update({"ODYSSEUS_DATA_DIR": a.dati, "CHROMADB_PORT": str(a.porta_chroma),
                  "ODYSSEUS_STARTUP_PROFILE": a.profilo, "ODYSSEUS_AVATAR2D_ENABLED": "0",
                  "ODYSSEUS_STARTUP_WARMUPS": "1"})
    for kv in a.env or []:
        k, _, v = kv.partition("=")
        env_o[k] = v
    cmd_c = [str(ROOT_PRINCIPALE / "chroma-venv/Scripts/chroma.exe"), "run", "--host", "127.0.0.1", "--port",
             str(a.porta_chroma), "--path", a.chroma_dati]
    cmd_o = [str(ROOT_PRINCIPALE / "odysseus/venv/Scripts/python.exe"), "-m", "uvicorn", "app:app", "--host",
             "127.0.0.1", "--port", str(a.porta_odysseus)]
    libera0 = ram_libera_mb()
    t0 = time.perf_counter()
    wall0 = time.time()
    comp: dict[str, dict] = {}
    try:
        if sb:  # stesso ordine del boot (_attiva): backend e frontend subito, senza attesa
            env_b = os.environ.copy()
            env_b.update({"BACKEND_PORT": str(a.porta_sb_back), "SHADOWBROKER_STARTUP_HEAVY_REFRESH_DELAY_S": "1"})
            env_f = os.environ.copy()
            env_f.update({"PORT": str(a.porta_sb_front), "HOSTNAME": "127.0.0.1",
                          "SHADOWBROKER_FRAME_ANCESTORS": "'self' http://localhost:7000 http://127.0.0.1:7000"})
            fe_cmd = (["node", "node_modules/next/dist/bin/next", "start"] if a.sb_front_cmd == "node"
                      else ["npm.cmd", "run", "start"])
            comp["sb-backend"] = {"p": _spawn("sb-backend", [str(ROOT_PRINCIPALE / "shadowbroker/backend/venv/Scripts/python.exe"),
                                                           "main.py"], str(Path(a.sb_backend_dir)), env_b),
                                  "spawn": time.perf_counter() - t0}
            comp["sb-frontend"] = {"p": _spawn("sb-frontend", fe_cmd, str(Path(a.sb_frontend_dir)), env_f),
                                   "spawn": time.perf_counter() - t0}
        pc = _spawn("chroma", cmd_c, str(ROOT_PRINCIPALE), env_c)
        comp["chroma"] = {"p": pc, "spawn": time.perf_counter() - t0}
        if not a.parallelo:
            # insieme (boot di oggi): Odysseus dopo la porta di Chroma. dopo: Odysseus solo quando anche SB e' pronto.
            attesa = ("chroma", "sb-backend", "sb-frontend") if sb and a.sequenza == "dopo" else ("chroma",)
            while time.perf_counter() - t0 < 90:
                _guardia(a)
                for nome, c in comp.items():  # sonda tutti gia' qui: il pronto di SB non e' piu censurato dall'attesa di Chroma
                    if c["p"].poll() is not None:
                        raise SystemExit(f"{nome} uscito con codice {c['p'].returncode} (log {OUT / ('scenario-' + nome + '.log')})")
                    if "pronto" not in c and _sonda(nome, a):
                        c["pronto"] = time.perf_counter() - t0
                if all("pronto" in comp[n] for n in attesa):
                    break
                time.sleep(0.25)
            else:
                if a.sequenza == "dopo":
                    raise SystemExit("scenario: SB/Chroma non pronti in 90 s prima di Odysseus")
        po = _spawn("odysseus", cmd_o, str(ody_dir), env_o)
        comp["odysseus"] = {"p": po, "spawn": time.perf_counter() - t0}
        fine = t0 + a.timeout
        while time.perf_counter() < fine:
            _guardia(a)
            for nome, c in comp.items():
                if c["p"].poll() is not None:
                    raise SystemExit(f"{nome} uscito con codice {c['p'].returncode} (log {OUT / ('scenario-' + nome + '.log')})")
                if "pronto" not in c and _sonda(nome, a):
                    c["pronto"] = time.perf_counter() - t0
            if all("pronto" in c for c in comp.values()):
                break
            time.sleep(0.1)
        else:
            raise SystemExit("scenario: non pronto in %ss: %s" % (a.timeout, {n: c.get("pronto") for n, c in comp.items()}))
        radici = {n: c["p"].pid for n, c in comp.items()}
        camp = []
        t_rip = time.perf_counter()
        while time.perf_counter() - t_rip < a.riposo:
            time.sleep(a.passo)
            _guardia(a)
            camp.append({n: campione([pid]) for n, pid in radici.items()})
        utili = [c for c in camp if c["odysseus"]["t"] - t_rip >= a.scarto] or camp[-2:]
        res = {"chi": a.chi, "odysseus_dir": str(ody_dir), "parallelo": a.parallelo, "profilo": a.profilo,
               "sequenza": a.sequenza, "t_tutto_pronto_s": round(max(c["pronto"] for c in comp.values()), 2),
               **({"sb_backend_dir": a.sb_backend_dir, "sb_frontend_dir": a.sb_frontend_dir,
                   "sb_front_cmd": a.sb_front_cmd} if sb else {}),
               "ram_libera_mb_prima": libera0, "ram_libera_mb_dopo": ram_libera_mb(), "componenti": {}}
        nati: dict = {}
        cmd = cmdlines([x["pid"] for n in comp for x in utili[-1][n]["procs"]], nati)
        for n in comp:
            d_cpu = delta_cpu(utili[0][n], utili[-1][n])
            d_t = utili[-1][n]["t"] - utili[0][n]["t"]
            res["componenti"][n] = {
                "t_spawn_s": round(comp[n]["spawn"], 2), "t_pronto_s": round(comp[n]["pronto"], 2),
                "ram_priv_mb_riposo_mediana": round(statistics.median(c[n]["priv_mb"] for c in utili), 1),
                "commit_mb_riposo_mediana": round(statistics.median(c[n]["commit_mb"] for c in utili), 1),
                "cpu_riposo_pct_di_un_core": round(100 * d_cpu / d_t, 2) if d_t > 0 else None,
                "processi": [{**{k: x[k] for k in ("pid", "nome", "priv_mb")}, "cmd": cmd.get(x["pid"], ""),
                              "nato_s": round(nati[x["pid"]] - wall0, 1) if x["pid"] in nati else None}
                             for x in utili[-1][n]["procs"]]}
        res["ram_priv_mb_totale_riposo"] = round(sum(v["ram_priv_mb_riposo_mediana"] for v in res["componenti"].values()), 1)
        res["richieste_al_finto_modello"] = sum(1 for _ in open(OUT / "scenario-fake.jsonl", encoding="utf-8"))             if (OUT / "scenario-fake.jsonl").exists() else 0
        return res
    finally:
        for c in comp.values():
            kill_albero(c["p"].pid)
        srv.shutdown()
        if creato:
            unlock(a.chi)


# ---------------------------------------------------------------- fake server modello
class _Fake(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    log_file: Path
    ritardo = 0.0

    def log_message(self, *a):
        pass

    def _reg(self, extra=None):
        riga = {"t": time.time(), "m": self.command, "path": self.path}
        riga.update(extra or {})
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(riga) + "\n")

    def _json(self, corpo, codice=200):
        b = json.dumps(corpo).encode()
        self.send_response(codice)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        p = self.path.split("?")[0]
        self._reg()
        if p in ("/health", "/healthz"):
            return self._json({"status": "ok"})
        if p in ("/v1/models", "/models"):
            ids = ["lfm3", "lfm3-occhi", "lfm3-voce"]
            return self._json({"object": "list", "data": [{"id": i, "object": "model"} for i in ids]})
        if p == "/running":
            return self._json({"running": []})
        if p == "/props":
            return self._json({"total_slots": 1, "default_generation_settings": {"n_ctx": 49152}, "model_path": "fake"})
        if p == "/slots":
            return self._json([{"id": 0, "n_ctx": 49152, "is_processing": False}])
        if p == "/metrics":
            b = b""
            self.send_response(200); self.send_header("Content-Length", "0"); self.end_headers()
            return
        return self._json({"error": "fake: non gestito"}, 404)

    def do_POST(self):
        p = self.path.split("?")[0]
        n = int(self.headers.get("Content-Length") or 0)
        corpo = self.rfile.read(n) if n else b""
        info = {"bytes": n}
        try:
            j = json.loads(corpo or b"{}")
            info.update(stream=bool(j.get("stream")), msgs=len(j.get("messages") or []), tools=len(j.get("tools") or []),
                        model=j.get("model"))
        except Exception:
            j = {}
        self._reg(info)
        if self.ritardo:
            time.sleep(self.ritardo)
        if p.endswith("/chat/completions") or p.endswith("/completions"):
            testo = "ok"
            if j.get("stream"):
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Transfer-Encoding", "chunked")
                self.end_headers()
                for ch in (
                    {"choices": [{"index": 0, "delta": {"role": "assistant", "content": testo}, "finish_reason": None}]},
                    {"choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                     "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}}):
                    d = f"data: {json.dumps(ch)}\n\n".encode()
                    self.wfile.write(f"{len(d):x}\r\n".encode() + d + b"\r\n")
                d = b"data: [DONE]\n\n"
                self.wfile.write(f"{len(d):x}\r\n".encode() + d + b"\r\n0\r\n\r\n")
                return
            return self._json({"id": "fake", "object": "chat.completion", "model": j.get("model", "lfm3"),
                               "choices": [{"index": 0, "message": {"role": "assistant", "content": testo},
                                            "finish_reason": "stop"}],
                               "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}})
        if p.startswith("/slots/"):
            return self._json({"id_slot": 0, "n_erased": 0})
        if p == "/tokenize":
            return self._json({"tokens": []})
        return self._json({"error": "fake: non gestito"}, 404)


def fake(porta: int, log: Path, ritardo_ms: int = 0) -> ThreadingHTTPServer:
    _Fake.log_file = log
    _Fake.ritardo = ritardo_ms / 1000
    log.parent.mkdir(parents=True, exist_ok=True)
    srv = ThreadingHTTPServer(("127.0.0.1", porta), _Fake)
    srv.daemon_threads = True
    return srv


# ---------------------------------------------------------------- prepara-dati
_SALTA = ("logs", "generated_images", "mail-attachments", "agent_workspace", "deep_research", "personal_uploads",
          "*.bak*", "app-prova.db", "email_urgency_cache", "emoji_cache")


def prepara_dati(dest: Path, fake_port: int, chroma_dest: Path | None) -> None:
    sorgente = Path("D:/assistenteeee/odysseus/data")
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(sorgente, dest, ignore=shutil.ignore_patterns(*_SALTA))  # sola lettura sull'originale
    db = sqlite3.connect(dest / "app.db")
    db.execute("update model_endpoints set base_url=?", (f"http://127.0.0.1:{fake_port}/v1",))
    db.commit()
    db.close()
    if chroma_dest:
        if chroma_dest.exists():
            shutil.rmtree(chroma_dest)
        shutil.copytree("D:/assistenteeee/chroma-data", chroma_dest)


def main() -> int:
    ap = argparse.ArgumentParser(prog="banco.py")
    sp = ap.add_subparsers(dest="c", required=True)
    f = sp.add_parser("fake"); f.add_argument("--porta", type=int, default=18012)
    f.add_argument("--log", default=str(OUT / "fake-modello.jsonl")); f.add_argument("--ritardo-ms", type=int, default=0)
    m = sp.add_parser("misura-processo")
    m.add_argument("--chi", required=True); m.add_argument("--nome", required=True)
    m.add_argument("--cmd", required=True, help='lista JSON, es. ["python.exe","-m","uvicorn",...]')
    m.add_argument("--cwd", required=True); m.add_argument("--env", action="append", help="K=V, ripetibile")
    g = m.add_mutually_exclusive_group(required=True)
    g.add_argument("--pronto-url"); g.add_argument("--pronto-porta", type=int)
    g.add_argument("--pronto-mcp", action="store_true", help="server MCP stdio: pronto alla risposta di initialize")
    m.add_argument("--pronto-testo", help="testo che la risposta deve contenere (es. '\"ready\": true')")
    m.add_argument("--timeout", type=float, default=180); m.add_argument("--riposo", type=float, default=60)
    m.add_argument("--passo", type=float, default=5); m.add_argument("--scarto", type=float, default=15)
    d = sp.add_parser("prepara-dati"); d.add_argument("--dest", required=True); d.add_argument("--fake-port", type=int, required=True)
    d.add_argument("--chroma-dest")
    sc = sp.add_parser("scenario"); sc.add_argument("--chi", required=True)
    sc.add_argument("--odysseus-dir", required=True); sc.add_argument("--dati", required=True)
    sc.add_argument("--chroma-dati", required=True); sc.add_argument("--profilo", default="vergilius-chat")
    sc.add_argument("--porta-odysseus", type=int, default=17000); sc.add_argument("--porta-chroma", type=int, default=18100)
    sc.add_argument("--porta-fake", type=int, default=18012); sc.add_argument("--parallelo", action="store_true")
    sc.add_argument("--env", action="append"); sc.add_argument("--timeout", type=float, default=240)
    sc.add_argument("--riposo", type=float, default=60); sc.add_argument("--passo", type=float, default=5)
    sc.add_argument("--scarto", type=float, default=15)
    sc.add_argument("--sb-backend-dir"); sc.add_argument("--sb-frontend-dir")  # se dati: stack con ShadowBroker (T20)
    sc.add_argument("--sb-front-cmd", choices=("npm", "node"), default="npm")
    sc.add_argument("--porta-sb-back", type=int, default=18000); sc.add_argument("--porta-sb-front", type=int, default=13000)
    sc.add_argument("--sequenza", choices=("insieme", "dopo"), default="insieme")  # dopo: Odysseus dopo SB+Chroma pronti
    sc.add_argument("--min-libera-mb", type=int, default=0); sc.add_argument("--abort-libera-mb", type=int, default=0)
    sp.add_parser("stato")
    for nome in ("lock", "unlock"):
        s = sp.add_parser(nome); s.add_argument("--chi", required=True)
    a = ap.parse_args()
    if a.c == "fake":
        srv = fake(a.porta, Path(a.log), a.ritardo_ms)
        print(f"finto modello su 127.0.0.1:{a.porta}, log {a.log}", flush=True)
        srv.serve_forever()
    elif a.c == "misura-processo":
        creato = lock(a.chi, os.getpid())
        try:
            print(json.dumps(misura_processo(a), indent=1))
        finally:
            if creato:
                unlock(a.chi)
    elif a.c == "scenario":
        print(json.dumps(scenario(a), indent=1))
    elif a.c == "prepara-dati":
        prepara_dati(Path(a.dest), a.fake_port, Path(a.chroma_dest) if a.chroma_dest else None)
    elif a.c == "stato":
        print(json.dumps({"porte_progetto_aperte": porte_progetto_aperte(), "ram_libera_mb": ram_libera_mb(),
                          "lock": LOCK.read_text(encoding="utf-8") if LOCK.exists() else None}))
    elif a.c == "lock":
        lock(a.chi, 0)
    elif a.c == "unlock":
        unlock(a.chi)
    return 0


if __name__ == "__main__":
    sys.exit(main())
