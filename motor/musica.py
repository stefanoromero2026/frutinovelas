"""Música ORIGINAL de película, creada con matemáticas (numpy): sin copyright y sin descargas.

Uso: ./fruti.sh musica        vuelve a crear sonidos/*.m4a
Cada pista dura 8 compases y se repite sin que se note el corte.
"""
import wave
from pathlib import Path
import numpy as np
from comun import RAIZ, run

SR = 44100
# nombre: (pulsos por minuto, acordes en notas MIDI, estilo)
PISTAS = {
    "suspenso": (92, [(50, 53, 57), (46, 50, 53), (43, 46, 50), (45, 49, 52)], "pulso"),
    "accion": (128, [(52, 55, 59), (48, 52, 55), (50, 54, 57), (47, 51, 54)], "tambor"),
    "romance": (72, [(48, 52, 55), (43, 47, 50), (45, 48, 52), (41, 45, 48)], "piano"),
    "misterio": (80, [(45, 48, 52), (41, 45, 48), (50, 53, 57), (44, 47, 52)], "piano"),
    "comedia": (112, [(48, 52, 55), (45, 48, 52), (50, 53, 57), (43, 47, 50)], "pizz"),
}
hz = lambda m: 440 * 2 ** ((m - 69) / 12)


def cuerda(m, n, det):
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * hz(m) * h * (1 + det) * t + 0.004 * h * np.sin(2 * np.pi * 5 * t)) / h ** 1.6 for h in range(1, 8))
    a = int(0.25 * SR)
    e = np.ones(n); e[:a] = np.linspace(0, 1, a); e[-a:] = np.linspace(1, 0, a)
    return x * e


def tecla(m, seg, brillo=1.8, cae=1.6):
    t = np.arange(int(seg * SR)) / SR
    x = sum(np.sin(2 * np.pi * hz(m) * h * np.sqrt(1 + 0.0004 * h * h) * t) * np.exp(-cae * h ** 0.6 * t) / h ** brillo for h in range(1, 9))
    return x * np.minimum(1, t / 0.004)


def tambor(f0=48, seg=0.9, cae=6):
    t = np.arange(int(seg * SR)) / SR
    return np.sin(2 * np.pi * (f0 * t + 2.2 * (1 - np.exp(-22 * t)))) * np.exp(-cae * t)


def crear(bpm, acordes, estilo, rng):
    beat = 60 / bpm; comp = 4 * beat; N = int(round(8 * comp * SR))
    mix = np.zeros((N, 2))

    def pon(x, seg, vol, pan=0.0):
        i = (int(seg * SR) + np.arange(len(x))) % N       # lo que sobra da la vuelta: el loop no se corta
        np.add.at(mix[:, 0], i, x * vol * (1 - pan) ** 0.5); np.add.at(mix[:, 1], i, x * vol * (1 + pan) ** 0.5)

    for c in range(8):
        ac, t0 = acordes[c % 4], c * comp
        n = int((comp + 0.25) * SR)
        fuerza = 0.8 if c < 4 else 1.0
        if estilo != "pizz":
            for k, m in enumerate(ac):
                pon(cuerda(m + 12, n, 0.0012), t0, 0.055 * fuerza, -0.5 + 0.5 * k)
                pon(cuerda(m, n, -0.0012), t0, 0.06 * fuerza, 0.5 - 0.5 * k)
        pon(cuerda(ac[0] - 12, n, 0), t0, 0.13)
        if estilo in ("pulso", "tambor"):
            for j in range(8):
                pon(tecla(ac[0] - 12 + (12 if j % 4 == 3 else 0), 0.35, 1.2, 7), t0 + j * beat / 2, 0.16 * fuerza)
            golpes = [0, 2.5] if estilo == "pulso" else [0, 0.75, 1.5, 2, 2.75, 3.5]
            for g in golpes:
                pon(tambor(), t0 + g * beat, 0.38 if g == 0 else 0.24)
            for j in (0, 3, 6):
                pon(tecla(ac[(j // 3) % 3] + 24, 1.4), t0 + j * beat / 2, 0.075 * fuerza, 0.3)
        if estilo == "piano":
            for j, k in enumerate((0, 1, 2, 1, 2, 1, 0, 1)):
                pon(tecla(ac[k] + 12, 2.2), t0 + j * beat / 2 + rng.uniform(0, 0.008), 0.11 * fuerza, -0.2 + 0.05 * j)
            pon(tecla(ac[2 if c % 2 else 1] + 24, 2.8), t0 + beat, 0.12 * fuerza, 0.25)
        if estilo == "pizz":
            for j, k in enumerate((0, 2, 1, 2, 0, 2, 1, 2)):
                pon(tecla(ac[k] + 12 + (12 if j == 6 else 0), 0.45, 1.5, 8), t0 + j * beat / 2, 0.17, 0.3 * (-1) ** j)
            pon(tambor(60, 0.4, 12), t0, 0.2); pon(tambor(60, 0.4, 12), t0 + 2 * beat, 0.16)
    # sala: ecos cortos circulares
    seco = mix.copy()
    for s, v in ((0.031, 0.28), (0.067, 0.2), (0.113, 0.15), (0.181, 0.1), (0.29, 0.06)):
        mix += v * np.roll(seco[:, ::-1], int(s * SR), axis=0)
    return np.tanh(1.3 * mix / np.abs(mix).max()) * 0.8


def main():
    d = RAIZ / "sonidos"; d.mkdir(exist_ok=True)
    for i, (n, (bpm, ac, est)) in enumerate(PISTAS.items()):
        x = crear(bpm, ac, est, np.random.default_rng(i))
        w = d / f"{n}.wav"
        with wave.open(str(w), "wb") as f:
            f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x * 32767).astype("<i2").tobytes())
        run(["-y", "-i", w, "-c:a", "flac", d / f"{n}.flac"]); w.unlink()
        print(f"{n}: {len(x) / SR:.1f} s")


if __name__ == "__main__":
    main()
