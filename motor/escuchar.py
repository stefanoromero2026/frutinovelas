#!/usr/bin/env python3
"""Escucha cada clip (Whisper) y lo compara con el guion.

Uso: ./fruti.sh escuchar videos/<serie> ep01 [03]
  - Sin números revisa todos los clips; con números solo esos (ej. 03).
Escribe <epNN>/audio.json (tiempos de cada frase, lo usa armar.py para subtítulos).
ERROR si Flow inventó frases, cambió palabras o faltó una frase del guion.
"""
import difflib
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path
import numpy as np
from comun import ffmpeg, info, leer_guion

UMBRAL_IGUAL = 0.80   # parecido mínimo para decir "dijo la frase"
UMBRAL_ALGO = 0.50    # por debajo de esto es una frase inventada


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9ñ ]+", " ", s).split()


def parecido(a, b):
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


def oir(f):
    """Audio del clip en el formato que entiende Whisper."""
    r = subprocess.run([ffmpeg(), "-v", "error", "-i", str(f), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True)
    if r.returncode:
        sys.exit(f"ERROR: no pude leer el audio de {f}")
    return np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768


def transcribir(clips):
    from faster_whisper import WhisperModel
    m = WhisperModel("small", device="cpu", compute_type="int8")
    res = {}
    for f in clips:
        segs = m.transcribe(oir(f), language="es", vad_filter=True)[0] if info(f)[3] else []
        res[f.stem] = [{"ini": round(s.start, 2), "fin": round(s.end, 2), "texto": s.text.strip()} for s in segs]
    return res


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    serie, ep = Path(sys.argv[1]).expanduser(), sys.argv[2]
    solo = {x.zfill(2) for x in sys.argv[3:]}
    epdir = serie / ep
    clips = sorted(p for p in (epdir / "clips").glob("*.mp4") if not solo or p.stem in solo)
    if not clips:
        print("ERROR: no hay clips en", epdir / "clips")
        sys.exit(1)
    guion = leer_guion(epdir / "guion.md")
    previo = {}
    if (epdir / "audio.json").exists():
        previo = json.loads((epdir / "audio.json").read_text(encoding="utf-8"))

    trans = transcribir(clips)
    errores, avisos, salida = [], [], dict(previo)

    for f in clips:
        n, dur = f.stem, info(f)[0]
        esperadas = guion.get(n, [])
        frases = []
        # Whisper a veces parte una frase del guion en 2 pedazos: los junto si juntos se parecen más
        # (repite hasta que no cambie: un tartamudeo "Fresa... yo... te lo puedo" sale en 3 pedazos)
        mejor = lambda txt: max([parecido(txt, t) for _, t in esperadas] + [0])
        segs = [dict(s) for s in trans[n]]
        cambio = True
        while cambio and len(segs) > 1:
            cambio = False
            for i in range(len(segs) - 1):
                a, b = segs[i], segs[i + 1]
                junto = a["texto"] + " " + b["texto"]
                mj = mejor(junto)
                if mj > max(mejor(a["texto"]), mejor(b["texto"])) + 0.05 and mj >= UMBRAL_ALGO:
                    segs[i:i + 2] = [{"ini": a["ini"], "fin": b["fin"], "texto": junto}]
                    cambio = True
                    break
        usadas = set()
        for s in segs:
            mejor, idx = 0, None
            for i, (q, t) in enumerate(esperadas):
                r = parecido(s["texto"], t)
                if r > mejor:
                    mejor, idx = r, i
            if idx is not None and mejor >= UMBRAL_ALGO:
                q, t = esperadas[idx]
                usadas.add(idx)
                frases.append({"ini": s["ini"], "fin": s["fin"], "quien": q, "texto": t, "dijo": s["texto"]})
                if mejor < UMBRAL_IGUAL:
                    errores.append(f'clip {n}: {q} cambió palabras. Guion: "{t}" · Dijo: "{s["texto"]}"')
            else:
                frases.append({"ini": s["ini"], "fin": s["fin"], "quien": "?", "texto": s["texto"], "dijo": s["texto"]})
                errores.append(f'clip {n}: Flow INVENTÓ una frase que no está en el guion: "{s["texto"]}" ({s["ini"]}-{s["fin"]} s)')
        for i, (q, t) in enumerate(esperadas):
            if i not in usadas:
                errores.append(f'clip {n}: falta la frase de {q}: "{t}"')
        hablado = sum(fr["fin"] - fr["ini"] for fr in frases)
        if hablado < dur * 0.5:
            avisos.append(f"clip {n}: solo hay {hablado:.1f} s de diálogo en {dur:.0f} s")
        salida[n] = {"duracion": dur, "frases": frases}
        print(f"clip {n}: " + " / ".join(f'[{x["ini"]}-{x["fin"]}] {x["quien"]}: {x["dijo"] or x["texto"]}' for x in frases))

    (epdir / "audio.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    for e in errores:
        print("ERROR:", e)
    for a in avisos:
        print("AVISO:", a)
    print(f"\n{'Hay errores de diálogo.' if errores else 'Diálogo OK.'} Guardado {epdir / 'audio.json'}")
    sys.exit(1 if errores else 0)


if __name__ == "__main__":
    main()
