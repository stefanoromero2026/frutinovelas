"""Mide si la voz y la imagen de cada clip quedaron en su lugar en el video final (armar lo usa solo).

Uso: ./fruti.sh sincronia final.mp4 clip.mp4 segundo_donde_empieza [clip.mp4 segundo ...]
"""
import subprocess
import sys
import numpy as np
from comun import ffmpeg, info

HZ, FPS, AN, AL = 16000, 30, 36, 64
MAX_MS = 20   # más que esto ya es un error


def _crudo(args):
    r = subprocess.run([ffmpeg(), "-v", "error", *map(str, args), "-"], capture_output=True)
    if r.returncode:
        sys.exit("ERROR al medir la sincronía: " + r.stderr.decode("utf-8", "replace")[-500:])
    return r.stdout


def _voz(f, tal_cual=False):
    """tal_cual=True: solo el audio que de verdad existe, sin rellenar huecos."""
    filtro = [] if tal_cual else ["-af", f"aresample={HZ}:async=1:first_pts=0"]
    b = _crudo(["-i", f, "-map", "0:a:0", *filtro, "-ac", 1, "-ar", HZ, "-f", "f32le"])
    return np.diff(np.frombuffer(b, np.float32), prepend=0)      # quita graves: así música y golpes estorban menos


def _imagen(f):
    b = _crudo(["-i", f, "-map", "0:v:0", "-vf", f"fps={FPS}:start_time=0,scale={AN}:{AL},format=gray", "-f", "rawvideo"])
    return np.frombuffer(b, np.uint8).reshape(-1, AL, AN).astype(np.float32)


def comprobar(final, clips, inicios):
    """Lista de problemas (vacía = todo bien)."""
    fa, fv, malos = _voz(final), _imagen(final), []
    real, imagen = len(_voz(final, True)) / HZ, len(fv) / FPS
    if abs(real - imagen) > 0.06 or abs(real - len(fa) / HZ) > 0.03:
        malos.append(f"al audio le faltan o sobran pedazos: hay {real:.2f} s de audio para {imagen:.2f} s de imagen")
    for c, ini in zip(clips, inicios):
        if info(c)[3]:
            a = _voz(c)
            tramos = [(k, a[int(k * HZ) : int((k + 1.5) * HZ)]) for k in np.arange(0, max(0.1, len(a) / HZ - 1), 1.5)]
            fuerte = max(float(np.sqrt((x ** 2).mean())) for _, x in tramos)
            for k, x in tramos:                              # por tramos: así se nota si se comió el inicio
                if fuerte < 1e-4 or np.sqrt((x ** 2).mean()) < fuerte * 0.4:
                    continue                                 # casi silencio: no hay voz que comparar
                m = HZ // 2                                  # busca hasta medio segundo antes o después
                p = int(round((ini + k) * HZ))
                y = np.pad(fa, (m, m + len(x)))[p : p + len(x) + 2 * m]
                n = len(y) + len(x)
                cc = np.fft.irfft(np.fft.rfft(y, n) * np.conj(np.fft.rfft(x, n)), n)[: 2 * m + 1]
                j = int(cc.argmax())
                igual = cc[j] / (np.linalg.norm(x) * np.linalg.norm(y[j : j + len(x)]) + 1e-9)
                ms = (j - m) * 1000 / HZ
                if igual < 0.4:
                    malos.append(f"clip {c.stem}: falta la voz en el segundo {k:.1f}")
                elif abs(ms) > MAX_MS:
                    malos.append(f"clip {c.stem}: la voz está corrida {ms:+.0f} ms en el segundo {k:.1f}")
        v = _imagen(c)[:, : AL * 6 // 10]                # sin la zona de los subtítulos
        p, k = int(round(ini * FPS)), range(3, len(v) - 3, 3)
        costo = {}
        for d in range(-10, 11):
            pares = [(p + d + i, i) for i in k if 0 <= p + d + i < len(fv)]
            costo[d] = np.mean([np.abs(fv[x][: AL * 6 // 10] - v[i]).mean() for x, i in pares]) if pares else 1e9
        d = min(costo, key=costo.get)
        if d and costo[0] > costo[d] * 1.1 + 0.05:       # si casi no hay movimiento, no se puede medir
            malos.append(f"clip {c.stem}: la imagen está corrida {d * 1000 / FPS:+.0f} ms")
    return malos


def main():
    from pathlib import Path
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    r = sys.argv[2:]
    malos = comprobar(sys.argv[1], [Path(x) for x in r[::2]], [float(x) for x in r[1::2]])
    print("\n".join(malos) or "SINCRONÍA OK")
    sys.exit(bool(malos))


if __name__ == "__main__":
    main()
