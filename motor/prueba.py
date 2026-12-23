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
        for i, c in enumerate(("red", "green", "blue", "orange", "purple"), 1):
            run(["-v", "error", "-y", "-f", "lavfi", "-i", f"color={c}:s=180x320:r=24:d=1.5", "-f", "lavfi", "-i", f"sine=f={200 * i}:d=1.5",
                 "-pix_fmt", "yuv420p", "-shortest", clips / f"{i:02d}.mp4"])
        motor("prompts", serie, "ep01")
        motor("revisar", serie, "ep01")
        motor("hoja", serie, "ep01")
        from escuchar import transcribir
        transcribir([clips / "01.mp4"])          # Whisper abre y escucha sin fallar
        motor("armar", serie, "ep01", "--titulo", "La Banda de Don Piña", "--capitulo", "1")
        d, w, h, audio = info(serie / "ep01" / "frutinovela-ep01.mp4")
        if not (10.5 < d < 12.5 and (w, h) == (1080, 1920) and audio):
            sys.exit(f"❌ El video de prueba salió mal: {d:.1f} s, {w}x{h}, audio={audio}")
    print("Prueba correcta: guion, prompts, títulos, voz, subtítulos, música y video funcionan.")


if __name__ == "__main__":
    main()
