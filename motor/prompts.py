"""Escribe SOLO los prompts, copiando la biblia letra por letra (así los personajes nunca cambian).

Uso: ./fruti.sh prompts videos/<serie> ep01
Lee biblia.md y ep01/guion.md. Crea:
  refs/prompts.md        una imagen por personaje y por lugar (se hacen UNA sola vez)
  ep01/cuadros.md        el primer cuadro de cada clip (imágenes gratis)
  ep01/prompts.md        el prompt de video de cada clip
"""
import re
import sys
from pathlib import Path
from comun import LINEA

VERBO = {"?": "asks", "!": "shouts"}


def biblia(serie):
    t = re.sub(r"<!--.*?-->", "", (serie / "biblia.md").read_text(encoding="utf-8"), flags=re.S)
    b, act = {"ESTILO": "", "pers": {}, "lug": {}}, None
    for l in map(str.strip, t.splitlines()):
        if m := re.match(r"###\s*PERSONAJE:\s*(\S+)", l):
            act = m[1].upper(); b["pers"][act] = {}
        elif l.startswith("## "):
            act = None
        elif l.startswith("ESTILO:"):
            b["ESTILO"] = l[7:].strip()
        elif m := re.match(r"LUGAR\s+(\S+)\s*:\s*(.+)", l):
            b["lug"][m[1].lower()] = m[2].strip()
        elif act and (m := re.match(r"(ES|DESC|VOZ|REF):\s*(.+)", l)):
            b["pers"][act][m[1]] = m[2].strip()
    return b


def clips(guion):
    out, act = {}, None
    for l in guion.read_text(encoding="utf-8").splitlines():
        if m := re.match(r"^###\s*(\d+)\s*$", l):
            act = out.setdefault(m[1].zfill(2), {"dial": []})
        elif m := LINEA.match(l):
            c = out.setdefault(m[1].zfill(2), {"dial": []})
            es, _, en = (m[3] or "").partition("/")
            c["dial"].append((m[2].strip().upper(), en.strip(), m[4]))
        elif act is not None and (m := re.match(r"^(LUGAR|IZQUIERDA|DERECHA|POSE|ACCION|CAMARA):\s*(.+)$", l.strip())):
            act[m[1]] = m[2].strip()
    return out


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    serie = Path(sys.argv[1]); ep = serie / sys.argv[2]
    b, cs = biblia(serie), clips(ep / "guion.md")
    fallas = []
    for n, p in b["pers"].items():
        fallas += [f"biblia: a {n} le falta {k}:" for k in ("ES", "DESC", "VOZ") if not p.get(k)]
    for n, c in cs.items():
        fallas += [f"guion {n}: falta {k}:" for k in ("LUGAR", "IZQUIERDA", "DERECHA", "POSE", "ACCION", "CAMARA") if not c.get(k)]
        fallas += [f"guion {n}: {q} necesita la actuación en inglés después de '/', ej. (furioso / furious, shouting)" for q, en, _ in c["dial"] if not en]
        fallas += [f"guion {n}: {c[k]} no está en la biblia" for k in ("IZQUIERDA", "DERECHA") if c.get(k) and c[k].upper() not in b["pers"]]
        if c.get("LUGAR") and c["LUGAR"].lower() not in b["lug"]:
            fallas.append(f"guion {n}: el lugar '{c['LUGAR']}' no está en la biblia")
    if not cs:
        fallas.append("guion: no encontré clips (### 01 … ### 05)")
    if fallas:
        print(*("ERROR: " + f for f in fallas), sep="\n"); sys.exit(1)

    P, L, E = b["pers"], b["lug"], b["ESTILO"]
    (serie / "refs").mkdir(exist_ok=True)
    refs = ["# Imágenes de referencia (Nano Banana, 9:16). Se hacen UNA sola vez."]
    refs += [f"\n## {n} referencia\n{E} One single character: {p['ES']}, {p['DESC']}. Full body, front view, standing, neutral expression, plain light grey background, alone. No text."
             for n, p in P.items()]
    refs += [f"\n## LUGAR {k} referencia\n{E} {v}. Empty place, no people, no characters, wide shot. No text." for k, v in L.items()]
    (serie / "refs" / "prompts.md").write_text("\n".join(refs) + "\n", encoding="utf-8")

    vid, cua = [], ["# Primer cuadro de cada clip (imagen gratis, 9:16)"]
    for n, c in sorted(cs.items()):
        iz, de, k = c["IZQUIERDA"].upper(), c["DERECHA"].upper(), c["LUGAR"].lower()
        usa = [f"{iz} referencia", f"{de} referencia", f"LUGAR {k} referencia"]
        antes = [m for m, d in sorted(cs.items()) if m < n and d["LUGAR"].lower() == k]
        if antes:
            usa.append(f"cuadro {antes[0]} (solo para que el lugar y la luz sean iguales)")
        cua.append(f"\n## cuadro {n}\nREFERENCIAS: {' + '.join(usa)}\n"
                   f"{E} Setting: {L[k]}. On the left, {iz} ({P[iz]['ES']}): {P[iz]['DESC']}. On the right, {de} ({P[de]['ES']}): {P[de]['DESC']}. "
                   f"{c['POSE']}. Framing: medium two-shot, both characters fully recognizable. Exactly two characters, identical to the reference images: "
                   f"same fruit heads, same faces, same outfits, same colors. No text.")
        quien = " ".join(f"{x} ({P[x]['ES']}) is {P[x]['DESC']}, voice: {P[x]['VOZ']}." for x in (iz, de))
        d = []
        for i, (q, en, fr) in enumerate(c["dial"]):
            d.append(f"{'Then ' if i else ''}{q} ({P[q]['ES']}), {en}, {VERBO.get(fr[-1], 'says')} \"{fr}\".")
        vid.append(f"## {n}\nLUGAR: {k}\nPERSONAJES: {iz}, {de}\n{E} Setting: {L[k]}. Characters: {quien} "
                   f"Action: {iz} on the left, {de} on the right; {c['ACCION']}. Camera: {c['CAMARA']}. "
                   f"Dialogue in Mexican Spanish: {' '.join(d)} They say ONLY these two lines, word for word, nothing else; "
                   f"after the last line there is a silent dramatic pause. Audio: clear voices and soft room ambience only, no background music. "
                   f"Both characters keep their fruit heads and exact outfits in every frame. No subtitles, no text on screen.\n")
    (ep / "cuadros.md").write_text("\n".join(cua) + "\n", encoding="utf-8")
    (ep / "prompts.md").write_text("\n".join(vid), encoding="utf-8")
    print(f"LISTO: refs/prompts.md ({len(P)} personajes, {len(L)} lugares), cuadros.md y prompts.md ({len(cs)} clips)")


if __name__ == "__main__":
    main()
