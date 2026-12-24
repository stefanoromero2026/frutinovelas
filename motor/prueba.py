"""Prueba rápida de la instalación: revisa el ejemplo y arma un video corto con clips de colores.

Uso: ./fruti.sh prueba     (no gasta créditos ni usa internet)
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from comun import RAIZ, info, run


def motor(nombre, *args):
    r = subprocess.run([sys.executable, str(RAIZ / "motor" / f"{nombre}.py"), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        sys.exit(f"❌ Falló '{nombre}':\n{r.stdout[-1500:]}{r.stderr[-1500:]}")


def main():
    with tempfile.TemporaryDirectory(prefix="prueba con espacios ñ ") as t:
        serie = Path(t) / "serie"
        shutil.copytree(RAIZ / "ejemplo", serie)
        clips = serie / "ep01" / "clips"; clips.mkdir()
        for i in range(1, 6):   # imagen que se mueve y ruido distinto en cada clip: así se puede medir la sincronía
            run(["-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s=180x320:r=24:d=1.5,hue=h={60 * i}", "-f", "lavfi",
                 "-i", f"anoisesrc=color=pink:seed={i}:a=0.4:d=1.5", "-pix_fmt", "yuv420p", clips / f"{i:02d}.mp4"])
        motor("prompts", serie, "ep01")
        motor("revisar", serie, "ep01")
        motor("hoja", serie, "ep01")
        from escuchar import transcribir
        transcribir([clips / "01.mp4"])          # Whisper abre y escucha sin fallar
        motor("armar", serie, "ep01", "--titulo", "La Banda de Don Piña", "--capitulo", "1")
        final = serie / "ep01" / "frutinovela-ep01.mp4"      # armar ya se detiene si algo quedó desincronizado
        d, w, h, audio = info(final)
        from sincronia import comprobar
        for nombre, corre in (("voz", ["-i", final, "-itsoffset", "0.06", "-i", final]), ("imagen", ["-itsoffset", "0.1", "-i", final, "-i", final]),
                              ("voz sin inicio", ["-i", final, "-ss", "3", "-i", final])):
            malo = Path(t) / "malo.mkv"                       # ¿la revisión de verdad descubre un video malo?
            run(["-v", "error", "-y", *corre, "-map", "0:v", "-map", "1:a", "-c", "copy", malo])
            if not comprobar(malo, sorted(clips.glob("*.mp4")), [2 + 1.5 * i for i in range(5)]):
                sys.exit(f"❌ La revisión de sincronía no descubrió este error: {nombre}")
        if not (10.5 < d < 12.5 and (w, h) == (1080, 1920) and audio):
            sys.exit(f"❌ El video de prueba salió mal: {d:.1f} s, {w}x{h}, audio={audio}")
    print("Prueba correcta: guion, prompts, títulos, voz, subtítulos, música, video y sincronía funcionan.")


if __name__ == "__main__":
    main()
