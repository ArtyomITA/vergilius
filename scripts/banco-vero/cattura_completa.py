r"""Catture nuove in un colpo (6 dic sera): quello che a mano erano 6 passi, con Odysseus rimesso com'era anche se
qualcosa va storto.
  1. modello lfm caricato in llama-swap (senza: system tagliato e max_tokens 4096)
  2. in fondo a vergilius.env: ODYSSEUS_BANCO_CATTURA=1 e VERGILIUS_HARNESS=off; riavvio di Odysseus
  3. cattura.py --casi ...; max_tokens portato a 32768 come le altre catture (nota in _banco)
  4. SEMPRE: righe tolte da vergilius.env e Odysseus riavviato normale
Uso: odysseus\venv\Scripts\python.exe -X utf8 scripts\banco-vero\cattura_completa.py --casi w1,w2,h1
Usa la GPU (il modello resta caricato): solo quando Adrian l'ha liberata.
"""
import argparse
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

BASE = Path("D:/assistenteeee")
PY = str(BASE / "odysseus/venv/Scripts/python.exe")
ENV = BASE / "vergilius.env"
QUI = Path(__file__).resolve().parent
MARCA = (b"\r\n# CATTURA-TEMP (cattura_completa.py): togliere dopo le catture\r\n"
         b"ODYSSEUS_BANCO_CATTURA=1\r\nVERGILIUS_HARNESS=off\r\n")


def carica_modello():
    corpo = json.dumps({"model": "lfm", "messages": [{"role": "user", "content": "ciao"}], "max_tokens": 5}).encode()
    req = urllib.request.Request("http://127.0.0.1:8012/v1/chat/completions", corpo, {"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=600).read()
    giro = json.loads(urllib.request.urlopen("http://127.0.0.1:8012/running", timeout=30).read())
    assert any(r.get("model") == "lfm" and r.get("state") == "ready" for r in giro.get("running", [])), giro


def riavvia():
    r = subprocess.run([PY, "-X", "utf8", str(BASE / "scripts/riavvia-odysseus.py")], capture_output=True, text=True,
                       timeout=1200)
    print("  riavvio:", (r.stdout.strip().splitlines() or ["?"])[-1])
    assert "pronto: True" in r.stdout, r.stdout[-500:] + r.stderr[-500:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--casi", required=True)
    casi = ap.parse_args().casi.split(",")
    prima = ENV.read_bytes()
    assert b"ODYSSEUS_BANCO_CATTURA" not in prima, "vergilius.env ha gia' la modalita' cattura: controllare a mano"
    print("1. modello"); carica_modello()
    try:
        print("2. modalita' cattura"); ENV.write_bytes(prima.rstrip(b"\r\n") + MARCA); riavvia()
        print("3. catture")
        r = subprocess.run([PY, "-X", "utf8", str(QUI / "cattura.py"), "--casi", ",".join(casi)], capture_output=True,
                           text=True, timeout=1800)
        print(r.stdout[-2000:], r.stderr[-1000:])
        for c in casi:
            f = QUI / "catture" / f"{c}.json"
            if not f.exists():
                print(f"  {c}: NESSUNA CATTURA"); continue
            p = json.loads(f.read_text(encoding="utf-8"))
            sistema = str(p["messages"][0].get("content") or "")
            if "truncated" in sistema.lower() or p.get("max_tokens") == 4096:
                print(f"  {c}: ATTENZIONE system tagliato o max 4096 (modello non caricato?)")
            if p.get("max_tokens") != 32768:
                p["_banco"]["nota"] = f"max_tokens {p.get('max_tokens')} -> 32768 come le altre catture"
                p["max_tokens"] = 32768
                f.write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"  {c}: ok, {len(p['messages'])} messaggi, {len(p.get('tools') or [])} strumenti")
    finally:
        print("4. Odysseus normale"); ENV.write_bytes(prima); riavvia()
        assert ENV.read_bytes() == prima


if __name__ == "__main__":
    sys.exit(main())
