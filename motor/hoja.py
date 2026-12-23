"""Pone juntas las referencias y los cuadros de cada clip para ver si un personaje cambió.

Uso: ./fruti.sh hoja videos/<serie> ep01 [03]     -> ep01/revisar/NN.jpg
Primera fila: las referencias y el primer cuadro. Segunda y tercera: el clip, un cuadro por segundo.
"""
import re
import sys
from pathlib import Path
import av
from PIL import Image, ImageOps
from prompts import biblia

A, H = 220, 392


def mini(im):
    return ImageOps.pad(im.convert("RGB"), (A, H), color=(25, 25, 25))


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    serie = Path(sys.argv[1]); ep = serie / sys.argv[2]; solo = {x.zfill(2) for x in sys.argv[3:]}
    b = biblia(serie)
    pr = (ep / "prompts.md").read_text(encoding="utf-8")
    (ep / "revisar").mkdir(exist_ok=True)
    hechos = 0
    for f in sorted((ep / "clips").glob("*.mp4")):
        if solo and f.stem not in solo:
            continue
        m = re.search(rf"^## {f.stem}\nLUGAR:.*\nPERSONAJES: (.+)$", pr, re.M)
        refs = [serie / b["pers"][n.strip()].get("REF", "-") for n in (m[1].split(",") if m else [])]
        refs.append(ep / "cuadros" / f"{f.stem}.jpg")
        arriba = [mini(Image.open(r)) for r in refs if r.is_file()]
        vistos, sig = [], 0.0
        with av.open(str(f)) as c:
            for fr in c.decode(video=0):
                if fr.time is not None and fr.time >= sig:
                    vistos.append(mini(fr.to_image())); sig += 1.0
        vistos = vistos[:8]
        hoja = Image.new("RGB", (A * 4, H * 3), (25, 25, 25))
        for i, im in enumerate(arriba[:4]):
            hoja.paste(im, (i * A, 0))
        for i, im in enumerate(vistos):
            hoja.paste(im, ((i % 4) * A, H * (1 + i // 4)))
        out = ep / "revisar" / f"{f.stem}.jpg"
        hoja.save(out, quality=88); print("HOJA:", out); hechos += 1
    if not hechos:
        sys.exit("ERROR: no hay clips que revisar en " + str(ep / "clips"))


if __name__ == "__main__":
    main()
