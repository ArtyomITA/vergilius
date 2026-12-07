"""Analisi del banco vero v2 (6 dic 2026), criterio scritto prima (revisione di Fable, sezione 7):
- per variante: giuste, pass^k (casi giusti in tutte le ripetizioni), inglese e italiano separati, lingua giusta,
  guardie (fughe, degenerate, "fatto" senza chiamate), token e giri medi;
- confronto a coppie contro il riferimento: media per caso sulle ripetizioni, differenza, ricampionamento dei casi
  10.000 volte, intervallo al 95%; distanza A/A fra le due copie (H2 e H2b) come soglia di rumore.
Uso: odysseus\\venv\\Scripts\\python.exe -X utf8 scripts\\banco-vero\\analisi_vero.py H0a H1 H2 H2b H3 ... [--rif H0a]
"""
import argparse
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))
from casi import CASI  # noqa: E402

LIN = {c["id"]: c.get("lingua", "it") for c in CASI}


_RIVALUTA = False


def carica(v):
    f = QUI / "risultati" / f"{v}.jsonl"
    righe = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []
    if _RIVALUTA and righe:  # stessi criteri per tutte le varianti (valuta() di adesso sulle prove salvate)
        import banco_vero as b
        casi = {c["id"]: c for c in CASI}
        for r in righe:
            g = r.get("giri") or []
            fuga = bool(g) and g[-1].get("fine") == "length"
            nuovo = b.valuta(casi[r["id"]], [tuple(x) for x in r.get("chiamate") or []], r.get("testo") or "", fuga)
            r.update(ok=nuovo["ok"], motivi=nuovo["motivi"], ok_lingua=nuovo["ok_lingua"])
    return righe


def per_caso(righe, chiave="ok"):
    d = defaultdict(list)
    for r in righe:
        d[r["id"]].append(1.0 if r.get(chiave) else 0.0)
    return {k: sum(v) / len(v) for k, v in d.items()}


def bootstrap(a, b, casi, n=10000, seme=7):
    rnd = random.Random(seme)
    diff = [b[c] - a[c] for c in casi]
    if not diff:
        return 0.0, 0.0, 0.0
    medie = sorted(sum(rnd.choice(diff) for _ in diff) / len(diff) for _ in range(n))
    return sum(diff) / len(diff), medie[int(0.025 * n)], medie[int(0.975 * n)]


def riga(v, righe):
    n = len(righe)
    if not n:
        return None
    ok = sum(r["ok"] for r in righe)
    pc = defaultdict(list)
    for r in righe:
        pc[r["id"]].append(r["ok"])
    passk = sum(all(x) for x in pc.values())
    en = [r for r in righe if LIN.get(r["id"]) == "en"]
    it = [r for r in righe if LIN.get(r["id"]) == "it"]
    mot = defaultdict(int)
    for r in righe:
        for m in r.get("motivi", []):
            if m.startswith(("fuga", "risposta degenerata", "dice fatto", "risposta finale vuota")):
                mot[m.split(":")[0]] += 1
    return {"variante": v, "righe": n, "ok": ok, "pct": 100 * ok / n, "passk": passk, "casi": len(pc),
            "en": f"{sum(r['ok'] for r in en)}/{len(en)}", "it": f"{sum(r['ok'] for r in it)}/{len(it)}",
            "lingua": f"{sum(r.get('ok_lingua', False) for r in righe)}/{n}",
            "token": sum(r.get("token", 0) for r in righe) / n, "giri": sum(r.get("n_giri", 0) for r in righe) / n,
            "s": sum(r.get("s", 0) for r in righe) / n, "guardie": dict(mot)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("varianti", nargs="+")
    ap.add_argument("--rif", default="H0a")
    ap.add_argument("--rivaluta", action="store_true", help="ricalcola ok con i criteri attuali di banco_vero.valuta")
    a = ap.parse_args()
    global _RIVALUTA
    _RIVALUTA = a.rivaluta
    dati = {v: carica(v) for v in a.varianti}
    print(f"{'variante':8}{'giuste':>12}{'%':>6}{'pass^k':>9}{'en':>9}{'it':>9}{'lingua ok':>11}{'token':>8}{'giri':>6}{'s':>6}  guardie")
    for v in a.varianti:
        x = riga(v, dati[v])
        if x:
            print(f"{v:8}{x['ok']:>6}/{x['righe']:<5}{x['pct']:>5.0f}%{x['passk']:>5}/{x['casi']:<3}{x['en']:>9}{x['it']:>9}"
                  f"{x['lingua']:>11}{x['token']:>8.0f}{x['giri']:>6.1f}{x['s']:>6.0f}  {x['guardie']}")
    rif = per_caso(dati.get(a.rif, []))
    if not rif:
        return
    print(f"\nconfronto a coppie contro {a.rif} (differenza in punti %, intervallo 95% ricampionando i casi)")
    for v in a.varianti:
        if v == a.rif or not dati[v]:
            continue
        pv = per_caso(dati[v])
        comuni = sorted(set(rif) & set(pv))
        tutti = bootstrap(rif, pv, comuni)
        en = bootstrap(rif, pv, [c for c in comuni if LIN[c] == "en"])
        it = bootstrap(rif, pv, [c for c in comuni if LIN[c] == "it"])
        f = lambda t: f"{100 * t[0]:+5.1f} [{100 * t[1]:+5.1f}, {100 * t[2]:+5.1f}]"  # noqa: E731
        print(f"  {v:6} tutti {f(tutti)}   en {f(en)}   it {f(it)}   casi {len(comuni)}")
    if "H2" in dati and "H2b" in dati and dati["H2"] and dati["H2b"]:
        a1, a2 = per_caso(dati["H2"]), per_caso(dati["H2b"])
        comuni = sorted(set(a1) & set(a2))
        print(f"\nprova A/A H2 contro H2b: {100 * bootstrap(a1, a2, comuni)[0]:+.1f} punti "
              f"(media dei |differenza per caso|: {100 * sum(abs(a1[c] - a2[c]) for c in comuni) / max(1, len(comuni)):.1f})")


if __name__ == "__main__":
    main()
