r"""Vergilius: scarica i modelli locali (primo avvio).

Vergilius funziona con modelli GGUF che stanno sul tuo disco: non sono nel
repository (pesano gigabyte) e non vengono mai caricati altrove. Questo script
li prende da Hugging Face e li mette dove il programma li cerca.

    python scripts/scarica-modelli.py           il necessario (~4,1 GB)
    python scripts/scarica-modelli.py --elenco  mostra cosa serve e cosa c'e' gia'

Cosa scarica, e perche':

  lfm       LFM3-VL-2B Q8_0 (1,8 GB) + proiettore visivo F16 (0,4 GB): il modello unico.
            Dal 6 nov 2026 Vergilius usa un solo modello per tutto: chat, strumenti,
            occhi (schermo, clic, immagini, video) e decisioni veloci. Io uso LFM3 1C,
            un fuso fatto da LFM3-1.7B e LFM3-VL-2B: finche' non e' pubblicato, LFM3-VL-2B
            ha la stessa architettura e lo stesso proiettore e prende il suo posto
            (in llama-swap/config.yaml metti LFM3-VL-2B-Q8_0.gguf al posto di LFM3-1C-Q8_0.gguf).
            Licenza LFM Open License v1.0 (base Apache 2.0): uso commerciale libero
            sotto i 10 milioni di dollari di ricavi annui. Scaricandolo ne accetti
            i termini: https://huggingface.co/LiquidAI/LFM3-VL-2B

  voce      LFM3-Omni-2B Q8_0 (1,8 GB) + proiettore audio F16 (0,9 GB): la voce, ancora in
            preparazione (oggi il ponte voce usa Parakeet e PocketTTS). Stessa licenza:
            https://huggingface.co/LiquidAI/LFM3-Omni-2B
            Smart Turn v3.2 CPU (9 MB, licenza BSD-2) in asr-models/: capisce dalla
            voce se hai finito di parlare. Resta spento finche' non accendi la leva
            ASR_SMART_TURN=1; il file si verifica con lo sha256 prima dell'uso.

Ha bisogno di `huggingface_hub` (pip install huggingface_hub) oppure, se c'e',
usa aria2c per scaricare piu' veloce. Riprende un download interrotto.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
MODELLI = RADICE / "models"
ASR = RADICE / "asr-models"

# (chiave, repo Hugging Face, file nel repo, cartella locale, GB, a cosa serve)
CATALOGO = [
    ("lfm", "LiquidAI/LFM3-VL-2B-GGUF", "LFM3-VL-2B-Q8_0.gguf",
     MODELLI, "LFM3-VL-2B-Q8_0.gguf", 1.8, "il modello unico: chat, strumenti, occhi (al posto di 1C)"),
    ("lfm", "LiquidAI/LFM3-VL-2B-GGUF", "mmproj-LFM3-VL-2B-F16.gguf",
     MODELLI, "mmproj-LFM3-VL-2B-F16.gguf", 0.4, "proiettore visivo, va con il modello"),
    ("voce", "LiquidAI/LFM3-Omni-2B-GGUF", "LFM3-Omni-2B-Q8_0.gguf",
     MODELLI, "LFM3-Omni-2B-Q8_0.gguf", 1.8, "la voce (in preparazione)"),
    ("voce", "LiquidAI/LFM3-Omni-2B-GGUF", "mmproj-LFM3-Omni-2B-F16.gguf",
     MODELLI, "mmproj-LFM3-Omni-2B-F16.gguf", 0.9, "proiettore audio, va con la voce"),
    ("voce", "pipecat-ai/smart-turn-v3", "smart-turn-v3.2-cpu.onnx",
     ASR, "smart-turn-v3.2-cpu.onnx", 0.009, "fine turno dalla voce, Smart Turn v3 (leva ASR_SMART_TURN)"),
]

FACOLTATIVI: set = set()

# Hash atteso dei file che lo dichiarano: dopo il download si controlla, e un file
# diverso si cancella (voce/fine_turno.py lo ricontrolla comunque al caricamento).
SHA256 = {
    "smart-turn-v3.2-cpu.onnx": "2bb026316b14a660486a75b1733cd3fbab8c2fd0314dc9af7be49f8cca967e4f",
}


def _sha_ok(destinazione: Path) -> bool:
    atteso = SHA256.get(destinazione.name)
    if not atteso:
        return True
    import hashlib

    h = hashlib.sha256()
    with open(destinazione, "rb") as f:
        for pezzo in iter(lambda: f.read(1 << 20), b""):
            h.update(pezzo)
    if h.hexdigest() == atteso:
        print("  sha256 verificato")
        return True
    print(f"  sha256 DIVERSO ({h.hexdigest()[:16]}...): file cancellato")
    destinazione.unlink(missing_ok=True)
    return False


def _peso(gb: float) -> str:
    return f"{gb * 1000:.0f} MB" if gb < 0.1 else f"{gb:.1f} GB"


def presenti() -> dict:
    return {v[4]: (v[3] / v[4]) for v in CATALOGO if (v[3] / v[4]).exists()}


def elenco() -> None:
    ci_sono = presenti()
    print(f"cartella modelli: {MODELLI}\n")
    gruppo = None
    for chiave, repo, remoto, cartella, locale, gb, perche in CATALOGO:
        if chiave != gruppo:
            print(f"  [{chiave}]")
            gruppo = chiave
        stato = "già presente" if locale in ci_sono else f"da scaricare, {_peso(gb)}"
        print(f"    {locale:44} {stato}")
        print(f"      {perche}")
    manca = sum(v[5] for v in CATALOGO if v[0] not in FACOLTATIVI and v[4] not in ci_sono)
    if manca:
        print(f"\n  totale da scaricare (senza i facoltativi): {manca:.1f} GB")
    else:
        print("\n  tutto il necessario è già sul disco.")


def _scarica_aria(url: str, destinazione: Path) -> bool:
    aria = shutil.which("aria2c")
    if not aria:
        return False
    destinazione.parent.mkdir(parents=True, exist_ok=True)
    print(f"  aria2c, 8 connessioni -> {destinazione.name}")
    r = subprocess.run([aria, "-x", "8", "-s", "8", "-k", "4M", "--continue=true",
                        "--summary-interval=15", "--console-log-level=warn",
                        "-d", str(destinazione.parent), "-o", destinazione.name, url])
    return r.returncode == 0 and destinazione.exists()


def _scarica_hf(repo: str, remoto: str, destinazione: Path) -> bool:
    try:
        from huggingface_hub import hf_hub_download
    except ImportError:
        print("  serve `pip install huggingface_hub` (oppure installa aria2c)")
        return False
    destinazione.parent.mkdir(parents=True, exist_ok=True)
    print(f"  huggingface_hub -> {destinazione.name}")
    percorso = hf_hub_download(repo_id=repo, filename=remoto, local_dir=str(destinazione.parent))
    scaricato = Path(percorso)
    if scaricato.resolve() != destinazione.resolve():
        scaricato.replace(destinazione)
    return destinazione.exists()


def scarica() -> int:
    ci_sono = presenti()
    da_fare = [v for v in CATALOGO if v[4] not in ci_sono]
    if not da_fare:
        print("Tutto già presente, niente da scaricare.")
        return 0
    totale = sum(v[5] for v in da_fare)
    print(f"Da scaricare: {len(da_fare)} file, circa {totale:.1f} GB\n")
    falliti = []
    for chiave, repo, remoto, cartella, locale, gb, perche in da_fare:
        destinazione = cartella / locale
        url = f"https://huggingface.co/{repo}/resolve/main/{remoto}?download=true"
        print(f"[{chiave}] {locale} ({_peso(gb)}) - {perche}")
        ok = _scarica_aria(url, destinazione) or _scarica_hf(repo, remoto, destinazione)
        ok = ok and _sha_ok(destinazione)
        if ok:
            mb = destinazione.stat().st_size / 1048576
            print(f"  fatto: {mb:,.0f} MB\n".replace(",", "."))
        else:
            falliti.append(locale)
            print("  NON riuscito\n")
    if falliti:
        print("Non scaricati: " + ", ".join(falliti))
        print("Riprova: il download riparte da dove si era fermato.")
        return 1
    print("Modelli pronti. Avvia Vergilius con AVVIA-VERGILIUS.bat")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Scarica i modelli locali di Vergilius")
    p.add_argument("--elenco", action="store_true", help="mostra cosa serve e cosa c'è già")
    a = p.parse_args()
    if a.elenco:
        elenco()
        return 0
    return scarica()


if __name__ == "__main__":
    sys.exit(main())
