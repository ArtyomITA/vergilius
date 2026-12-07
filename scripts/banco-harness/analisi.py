"""Analisi del giro 3+ (5 dic 2026): per caso k/rip di ogni variante, classi di errore, casi che separano le varianti.
Uso: odysseus\\venv\\Scripts\\python.exe -X utf8 analisi.py V0 P1 P2 P3 [--dir risultati]
"""
import argparse
import collections
import json
import re
from pathlib import Path

QUI = Path(__file__).parent


def carica(d, var):
    f = d / f"{var}.jsonl"
    return [json.loads(r) for r in f.read_text(encoding="utf-8").splitlines() if r.strip()] if f.exists() else []


def classe(m):
    if "risposta finale vuota" in m:
        return "vuota"
    if m.startswith("primo strumento nessuno"):
        return "nessuno strumento"
    if m.startswith("primo strumento"):
        return "strumento sbagliato"
    if m.startswith("vietato") or "vietat" in m:
        return "vietato"
    if m.startswith("mancano"):
        return "manca uno"
    if "sequenza" in m or "catena" in m:
        return "catena"
    return re.sub(r"[\[(].*", "", m).strip()[:30]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("varianti", nargs="+")
    ap.add_argument("--dir", default="risultati")
    a = ap.parse_args()
    d = QUI / a.dir
    dati = {v: carica(d, v) for v in a.varianti}
    ids = []
    for v in a.varianti:
        for r in dati[v]:
            if r["id"] not in ids:
                ids.append(r["id"])
    ok = {v: collections.defaultdict(list) for v in a.varianti}
    for v, rr in dati.items():
        for r in rr:
            ok[v][r["id"]].append(r["ok"])

    print("totali (ok / righe, casi stabili ok = tutte le ripetizioni)")
    for v in a.varianti:
        rr = dati[v]
        stab = sum(1 for i in ids if ok[v][i] and all(ok[v][i]))
        sm = sum(r["s"] for r in rr) / max(1, len(rr))
        gruppi = collections.defaultdict(lambda: [0, 0])
        for r in rr:
            gruppi[r["gruppo"]][0] += r["ok"]
            gruppi[r["gruppo"]][1] += 1
        g = "  ".join(f"{k} {x}/{n}" for k, (x, n) in gruppi.items())
        print(f"  {v:10} {sum(r['ok'] for r in rr):4}/{len(rr):<4} stabili {stab:3}/{len(ids)}  s {sm:5.1f}  | {g}")

    print("\nclassi di errore (righe)")
    for v in a.varianti:
        c = collections.Counter(classe(m) for r in dati[v] if not r["ok"] for m in r["motivi"][:1])
        print(f"  {v:10} " + ", ".join(f"{k} {n}" for k, n in c.most_common()))

    print("\ncasi che separano (k/rip per variante; solo dove le varianti differiscono)")
    print("  caso  " + " ".join(f"{v:>8}" for v in a.varianti))
    for i in ids:
        celle = [f"{sum(ok[v][i])}/{len(ok[v][i])}" if ok[v][i] else "-" for v in a.varianti]
        frazioni = {round(sum(ok[v][i]) / len(ok[v][i]), 2) for v in a.varianti if ok[v][i]}
        if len(frazioni) > 1:
            print(f"  {i:5} " + " ".join(f"{c:>8}" for c in celle))
    sempre_ko = [i for i in ids if all(ok[v][i] and not any(ok[v][i]) for v in a.varianti)]
    print("\nsempre ko in tutte:", " ".join(sempre_ko) or "nessuno")


if __name__ == "__main__":
    main()
