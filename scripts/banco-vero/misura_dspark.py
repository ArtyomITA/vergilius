"""Misura veloce DSpark (5 dic 2026): server temporaneo sulla porta 5899, llama-swap non si tocca.
Stessi prompt, temperatura 0, 1 slot, contesto 8K; tok/s di generazione dai timings di llama-server."""
import json
import subprocess
import sys
import time
import urllib.request

M = "d:/assistenteeee/models"
D = "d:/dspark-pilota/liquid-fusion-dspark"
ATT8 = "d:/assistenteeee/llama-lfm3v-att8/llama-server.exe"
B12864 = "e:/vergilius-lab/llama-b12864/llama-server.exe"
BASE = ["--host", "127.0.0.1", "--port", "5899", "-m", f"{M}/Liquid-Fusion-VL-2B-Q8_0.gguf", "-c", "8192",
        "-np", "1", "-ngl", "99", "-fa", "on", "--jinja", "--reasoning", "on", "-ctk", "f16", "-ctv", "f16"]
NGRAM = ["--spec-type", "ngram-mod", "--spec-ngram-mod-n-min", "1", "--spec-ngram-mod-n-max", "7",
         "--spec-ngram-mod-n-match", "12"]
DSPARK = lambda q: ["-md", f"{D}/Liquid-Fusion-VL-2B-DSpark-{q}.gguf", "--spec-type", "draft-dspark",  # noqa: E731
                    "--spec-draft-n-max", "5", "-ngld", "99"]
CONFIG = [("att8 nessuna bozza", ATT8, []), ("att8 ngram-mod (oggi)", ATT8, NGRAM),
          ("b12864 nessuna bozza", B12864, []), ("b12864 DSpark Q8_0", B12864, DSPARK("Q8_0")),
          ("b12864 DSpark Q4_K_M", B12864, DSPARK("Q4_K_M"))]
PROMPT = {
    "codice": "Scrivi una funzione Python che legge un CSV di ordini e restituisce il totale per cliente, con docstring e test.",
    "json": "Restituisci SOLO un array JSON di 12 oggetti con i campi nome, paese, popolazione, capitale (true/false) "
            "per 12 citta' europee.",
    "prosa": "Raccontami in italiano, in tre paragrafi, la storia del porto di Genova.",
}


def chiedi(testo):
    corpo = {"messages": [{"role": "user", "content": testo}], "max_tokens": 600, "temperature": 0}
    req = urllib.request.Request("http://127.0.0.1:5899/v1/chat/completions", json.dumps(corpo).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        d = json.loads(r.read())
    m = d["choices"][0]["message"]
    return d["timings"], (m.get("reasoning_content") or "") + "\n---\n" + (m.get("content") or "")


def main():
    esiti = {}
    for nome, exe, extra in CONFIG:
        p = subprocess.Popen([exe, *BASE, *extra], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(120):
                time.sleep(1)
                try:
                    urllib.request.urlopen("http://127.0.0.1:5899/health", timeout=2)
                    break
                except Exception:  # noqa: BLE001
                    if p.poll() is not None:
                        break
            if p.poll() is not None:
                print(f"{nome:24} NON PARTE")
                continue
            chiedi("ciao")  # riscaldamento
            riga = {}
            for k, t in PROMPT.items():
                tm, testo = chiedi(t)
                acc = f" acc {tm['draft_n_accepted'] / tm['draft_n']:.0%}" if tm.get("draft_n") else ""
                riga[k] = (round(tm["predicted_per_second"], 1), acc, testo)
            esiti[nome] = riga
            print(f"{nome:24}" + "".join(f"  {k} {v[0]:6.1f} tok/s{v[1]:9}" for k, v in riga.items()), flush=True)
        finally:
            p.terminate()
            p.wait(timeout=30)
            time.sleep(3)
    # greedy: stesso testo con e senza bozza, stessa build
    for a, b in (("att8 nessuna bozza", "att8 ngram-mod (oggi)"), ("b12864 nessuna bozza", "b12864 DSpark Q8_0"),
                 ("b12864 nessuna bozza", "b12864 DSpark Q4_K_M")):
        if a in esiti and b in esiti:
            uguali = [k for k in PROMPT if esiti[a][k][2] == esiti[b][k][2]]
            print(f"greedy {b} vs {a}: uguali {len(uguali)}/{len(PROMPT)} {uguali}")


if __name__ == "__main__":
    sys.exit(main())
