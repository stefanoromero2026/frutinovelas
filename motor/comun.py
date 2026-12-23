"""Cosas que usan todos los programas del motor."""
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
LINEA = re.compile(r'^\s*(\d+)\s*\|\s*([^:(|]+?)\s*(?:\(([^)]*)\))?\s*:\s*"(.+)"\s*$')


def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def run(args, cwd=None):
    """Corre ffmpeg (args SIN la palabra ffmpeg). Se detiene con un mensaje claro si falla."""
    r = subprocess.run([ffmpeg(), "-hide_banner", *[str(a) for a in args]], capture_output=True, cwd=cwd)
    err = r.stderr.decode("utf-8", "replace")
    if r.returncode != 0:
        sys.exit("ERROR al procesar el video:\n" + err[-1500:])
    return err


def info(f):
    """(duración en segundos, ancho, alto, tiene_audio)"""
    import av
    with av.open(str(f)) as c:
        v = c.streams.video[0] if c.streams.video else None
        return (c.duration or 0) / 1e6, v.width if v else 0, v.height if v else 0, bool(c.streams.audio)


def leer_guion(p):
    """{'01': [(QUIEN, frase), ...]}"""
    lineas = {}
    if Path(p).exists():
        for l in Path(p).read_text(encoding="utf-8").splitlines():
            m = LINEA.match(l)
            if m:
                lineas.setdefault(m.group(1).zfill(2), []).append((m.group(2).strip().upper(), m.group(4)))
    return lineas
