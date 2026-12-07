"""DSpark v1 contro f3 (6 dic 2026): stessa build att8-dspark-v1, stessi flag di produzione, server temporaneo 5899,
1 slot. Prompt: codice, JSON, prosa (temp 0) + 3 payload veri di Vergilius dalle catture (parametri della cattura).
Ogni prompt 2 volte; tok/s di generazione e accettazione della bozza dai timings di llama-server."""
import json
import sys
import os
import subprocess
import time
import urllib.request
from pathlib import Path

EXE = "c:/vergilius-build/att8-dspark-v1/llama-server.exe"
M = "d:/assistenteeee/models"
BOZZE = {"v1": "d:/dspark-pilota/liquid-fusion-dspark/Liquid-Fusion-VL-2B-DSpark-Q8_0.gguf",
         "f3": f"{M}/Liquid-Fusion-VL-2B-DSpark-f3-Q8_0.gguf"}
CAT = Path(__file__).parent / "catture"
BASE = ["--host", "127.0.0.1", "--port", "5899", "-m", f"{M}/Liquid-Fusion-VL-2B-Q8_0.gguf", "-c", "49152", "-np", "1",
        "-ngl", "99", "-fa", "on", "-ctk", "f16", "-ctv", "f16", "--cache-ram", "0", "--jinja", "--reasoning", "on",
        "-ngld", "99", "-ctkd", "f16", "-ctvd", "f16", "--spec-type", "ngram-mod,draft-dspark", "--spec-draft-n-max", "3",
        "--spec-ngram-mod-n-min", "1", "--spec-ngram-mod-n-max", "7", "--spec-ngram-mod-n-match", "12"]
SEMPLICI = {
    "codice": "Scrivi una funzione Python che legge un CSV di ordini e restituisce il totale per cliente, con docstring e test.",
    "json": "Restituisci SOLO un array JSON di 12 oggetti con i campi nome, paese, popolazione, capitale (true/false) "
            "per 12 citta' europee.",
    "prosa": "Raccontami in italiano, in tre paragrafi, la storia del porto di Genova.",
}
VERI = ["n3", "e3", "v3"]  # aerei sul Baltico, contratti Pentagono sulla mappa, prezzo Leonardo


def chiedi(corpo):
    req = urllib.request.Request("http://127.0.0.1:5899/v1/chat/completions", json.dumps(corpo).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        return json.loads(r.read())["timings"]


def corpi():
    for k, t in SEMPLICI.items():
        yield k, {"messages": [{"role": "user", "content": t}], "max_tokens": 600, "temperature": 0}
    for i in VERI:
        p = json.loads((CAT / f"{i}.json").read_text(encoding="utf-8"))
        p.pop("_banco", None)
        p.pop("stream_options", None)
        p["stream"] = False
        p.pop("session_id", None)
        yield f"vergilius-{i}", p


def main():
    esiti = {}
    ordine = sys.argv[1:] or list(BOZZE)  # es. "f3 v1": ordine invertito contro il calore
    for nome, bozza in ((n, BOZZE[n]) for n in ordine):
        t = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu,clocks.gr", "--format=csv,noheader"],
                           capture_output=True, text=True).stdout.strip()
        print(f"{nome}: GPU prima della misura {t}", flush=True)
        env = dict(os.environ, LLAMA_SPEC_MAX_SLOTS="1")
        p = subprocess.Popen([EXE, *BASE, "-md", bozza], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(180):
                time.sleep(1)
                try:
                    urllib.request.urlopen("http://127.0.0.1:5899/health", timeout=2)
                    break
                except Exception:  # noqa: BLE001
                    if p.poll() is not None:
                        break
            if p.poll() is not None:
                print(f"{nome}: NON PARTE")
                continue
            chiedi({"messages": [{"role": "user", "content": "ciao"}], "max_tokens": 20})
            for k, corpo in corpi():
                tps, acc_n, acc_d = [], 0, 0
                for _ in range(2):
                    t = chiedi(corpo)
                    tps.append(t["predicted_per_second"])
                    acc_n += t.get("draft_n_accepted") or 0
                    acc_d += t.get("draft_n") or 0
                esiti.setdefault(k, {})[nome] = (sum(tps) / len(tps), acc_n / acc_d if acc_d else 0)
                print(f"{nome} {k:14} {esiti[k][nome][0]:6.1f} tok/s  accettazione {esiti[k][nome][1]:.0%}", flush=True)
        finally:
            p.terminate()
            p.wait(timeout=30)
            time.sleep(3)
    print("\nprompt          v1 tok/s (acc)     f3 tok/s (acc)     differenza")
    for k, r in esiti.items():
        if "v1" in r and "f3" in r:
            print(f"{k:14} {r['v1'][0]:6.1f} ({r['v1'][1]:.0%})     {r['f3'][0]:6.1f} ({r['f3'][1]:.0%})     "
                  f"{(r['f3'][0] / r['v1'][0] - 1):+.1%}")


if __name__ == "__main__":
    main()
