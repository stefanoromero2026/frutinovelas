"""Mezcla voz + canción + efectos muestra por muestra (sin cadenas de filtros que puedan perder pedazos)."""
import re
import sys
import wave
import numpy as np
from comun import run

HZ, B = 48000, 240          # B = bloques de 5 ms


def leer(f, tmp):
    """Cualquier audio -> matriz (muestras, 2) a 48 kHz."""
    w = tmp / "leer.wav"
    run(["-v", "error", "-y", "-i", f, "-map", "0:a:0", "-ac", "2", "-ar", str(HZ), "-c:a", "pcm_s16le", w])
    with wave.open(str(w), "rb") as x:
        return np.frombuffer(x.readframes(x.getnframes()), np.int16).reshape(-1, 2).astype(np.float32) / 32768


def guardar(a, f):
    with wave.open(str(f), "wb") as x:
        x.setnchannels(2); x.setsampwidth(2); x.setframerate(HZ)
        x.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())


def volumen(a, tmp):
    """Volumen en LUFS (solo mide, no toca el audio)."""
    w = tmp / "medir.wav"
    guardar(a, w)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", run(["-i", w, "-af", "ebur128", "-f", "null", "-"]))
    return max(float(m[-1]), -60.0) if m else -60.0


def _bloques(a):
    n = -(-len(a) // B)
    return np.abs(np.pad(a, ((0, n * B - len(a)), (0, 0)))).reshape(n, -1).max(1)


def _curva(g, n):
    return np.interp(np.arange(n), np.arange(len(g)) * B + B / 2, g).astype(np.float32)[:, None]


def mezclar(voz, fondo, efectos, tmp):
    """voz: matriz; fondo: matriz o None; efectos: [(segundo, matriz, volumen)]. Devuelve EXACTAMENTE len(voz) muestras."""
    n = len(voz)
    sal = voz.copy()
    if fondo is not None and len(fondo):
        f = np.tile(fondo, (-(-n // len(fondo)), 1))[:n]
        f = f * 10 ** ((-27 - volumen(f, tmp)) / 20)
        env, g = 0.0, []
        for p in _bloques(voz):                                   # la canción baja cuando alguien habla
            env += (p - env) * (0.15 if p > env else 0.0125)
            g.append(min(1.0, (max(env, 1e-6) / 0.02) ** -0.8))
        f = f * _curva(np.array(g), n)
        e, s = int(0.6 * HZ), int(1.2 * HZ)
        f[:e] *= np.linspace(0, 1, e)[:, None]
        f[-s:] *= np.linspace(1, 0, s)[:, None]
        sal += f
    for t, x, v in efectos:
        i = max(0, int(t * HZ))
        x = x[: max(0, n - i)]
        sal[i : i + len(x)] += x * v
    techo = 10 ** (-1.5 / 20)
    for _ in range(2):                                            # volumen de TikTok sin saturar
        sal = sal * 10 ** ((-14 - volumen(sal, tmp)) / 20)
        g = np.minimum(1, techo / np.maximum(_bloques(sal), 1e-6))
        g = np.lib.stride_tricks.sliding_window_view(np.pad(g, 6, mode="edge"), 13).min(1)
        g = np.convolve(np.pad(g, 4, mode="edge"), np.ones(9) / 9, "valid")
        sal = np.clip(sal * _curva(g, n), -techo, techo)
    if len(sal) != n:
        sys.exit("ERROR: la mezcla cambió de duración")
    return sal
