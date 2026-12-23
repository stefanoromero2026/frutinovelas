#!/usr/bin/env python3
"""Revisa la consistencia de un episodio de frutinovela ANTES de gastar créditos.

Uso: ./fruti.sh revisar videos/<serie> ep01
Compara biblia.md, epNN/guion.md y epNN/prompts.md.
Sale con código 1 si hay ERRORES.
"""
import re
import sys
from pathlib import Path

MAX_PALABRAS = 15
MAX_FRASES = 2
MAX_PERSONAJES = 2
CLIPS = 5

errores, avisos = [], []


def err(m):
    errores.append(m)


def aviso(m):
    avisos.append(m)


def norm(s):
    s = s.replace("“", '"').replace("”", '"').replace("’", "'")
    return re.sub(r"\s+", " ", s).strip()


def comillas(s):
    return [norm(q) for q in re.findall(r'"([^"]+)"', norm(s))]


def leer_biblia(p):
    t = p.read_text(encoding="utf-8")
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    b = {"estilo": None, "pers": {}, "lugares": {}}
    actual = None
    for linea in t.splitlines():
        l = linea.strip()
        m = re.match(r"^###\s*PERSONAJE:\s*(\S+)", l)
        if m:
            actual = m.group(1).upper()
            b["pers"][actual] = {}
            continue
        if l.startswith("## "):
            actual = None
        if l.startswith("ESTILO:"):
            b["estilo"] = norm(l[7:])
        m = re.match(r"^LUGAR\s+([\w\-áéíóúñ]+)\s*:\s*(.+)$", l, re.I)
        if m:
            b["lugares"][m.group(1).lower()] = norm(m.group(2))
        if actual:
            for k in ("ES", "DESC", "VOZ", "REF"):
                if l.startswith(k + ":"):
                    b["pers"][actual][k] = norm(l[len(k) + 1:])
    return b


def leer_prompts(p):
    t = p.read_text(encoding="utf-8")
    bloques = {}
    for m in re.finditer(r"^##\s*(\d+)\s*$(.*?)(?=^##\s*\d+\s*$|\Z)", t, re.S | re.M):
        num = m.group(1).zfill(2)
        cuerpo = m.group(2)
        lugar, pers, texto = None, [], []
        for linea in cuerpo.splitlines():
            l = linea.strip()
            if l.upper().startswith("LUGAR:"):
                lugar = l.split(":", 1)[1].strip().lower()
            elif l.upper().startswith("PERSONAJES:"):
                pers = [x.strip().upper() for x in l.split(":", 1)[1].split(",") if x.strip()]
            elif l:
                texto.append(l)
        bloques[num] = {"lugar": lugar, "pers": pers, "texto": norm(" ".join(texto))}
    return bloques


def leer_guion(p):
    lineas = []
    texto = p.read_text(encoding="utf-8")
    if not re.search(r"^##\s*Verdad", texto, re.M | re.I):
        err("guion: falta la sección '## Verdad' (culpable, víctima, quién sabe qué)")
    for i, linea in enumerate(texto.splitlines(), 1):
        m = re.match(r'^\s*(\d+)\s*\|\s*([^:(]+?)\s*(\(([^)]*)\))?\s*:\s*(.+)$', linea)
        if m:
            qs = comillas(m.group(5))
            if not qs:
                err(f"guion línea {i}: la frase no está entre comillas")
                continue
            if not m.group(4):
                err(f"guion línea {i}: falta la actuación entre paréntesis, ej. PIÑA (nervioso, tartamudea): \"…\"")
            lineas.append((m.group(1).zfill(2), m.group(2).strip().upper(), qs[0]))
    return lineas


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    serie, ep = Path(sys.argv[1]).expanduser(), sys.argv[2]
    rutas = {"biblia": serie / "biblia.md", "guion": serie / ep / "guion.md", "prompts": serie / ep / "prompts.md"}
    for n, r in rutas.items():
        if not r.exists():
            print(f"ERROR: no existe {r}")
            sys.exit(1)

    b = leer_biblia(rutas["biblia"])
    pr = leer_prompts(rutas["prompts"])
    gu = leer_guion(rutas["guion"])

    # --- biblia ---
    if not b["estilo"]:
        err("biblia: falta la línea ESTILO:")
    if not b["pers"]:
        err("biblia: no hay personajes (### PERSONAJE: NOMBRE)")
    if not b["lugares"]:
        err("biblia: no hay lugares (LUGAR clave: descripción)")
    for n, d in b["pers"].items():
        for k in ("DESC", "VOZ"):
            if not d.get(k) or "<" in d.get(k, ""):
                err(f"biblia: {n} no tiene {k}: completo")
        ref = d.get("REF")
        if not ref or "<" in ref:
            aviso(f"biblia: {n} no tiene REF (imagen de referencia); la consistencia dependerá solo del texto")
        elif not (serie / ref).exists():
            aviso(f"biblia: la imagen REF de {n} no existe todavía ({ref})")
    for n, d in b["pers"].items():
        dd = (d.get("DESC") or "").lower()
        if dd and "adult" not in dd:
            err(f"biblia: la DESC de {n} no dice 'adult' (sin eso Flow puede hacerlo niño)")
        if re.search(r"\b(girl|boy|kid|child|teen)\b", dd) or "young woman" in dd:
            err(f"biblia: la DESC de {n} tiene palabras de niño/joven ('girl', 'young woman'…): usa 'adult woman in her thirties'")
    descs = [d.get("DESC") for d in b["pers"].values() if d.get("DESC")]
    if len(descs) != len(set(descs)):
        err("biblia: dos personajes tienen la misma DESC")

    # --- prompts ---
    if len(pr) != CLIPS:
        err(f"prompts: hay {len(pr)} clips y deben ser {CLIPS} (## 01 … ## {CLIPS:02d})")
    esperados = [f"{i:02d}" for i in range(1, CLIPS + 1)]
    for e in esperados:
        if e not in pr:
            err(f"prompts: falta el clip ## {e}")

    lugares_usados = set()
    frases_prompt = {}
    for num, c in sorted(pr.items()):
        t = c["texto"]
        tag = f"clip {num}"
        if not t:
            err(f"{tag}: el prompt está vacío")
            continue
        if b["estilo"] and b["estilo"] not in t:
            err(f"{tag}: el ESTILO no está copiado letra por letra")
        if not c["lugar"]:
            err(f"{tag}: falta la línea LUGAR:")
        elif c["lugar"] not in b["lugares"]:
            err(f"{tag}: el LUGAR '{c['lugar']}' no existe en la biblia")
        else:
            lugares_usados.add(c["lugar"])
            if b["lugares"][c["lugar"]] not in t:
                err(f"{tag}: la descripción del LUGAR '{c['lugar']}' no está copiada letra por letra")
        if not c["pers"]:
            err(f"{tag}: falta la línea PERSONAJES:")
        if len(c["pers"]) > MAX_PERSONAJES:
            err(f"{tag}: tiene {len(c['pers'])} personajes; máximo {MAX_PERSONAJES} (Flow mezcla las caras)")
        for n in c["pers"]:
            if n not in b["pers"]:
                err(f"{tag}: el personaje {n} no está en la biblia")
                continue
            for k in ("DESC", "VOZ"):
                v = b["pers"][n].get(k)
                if v and v not in t:
                    err(f"{tag}: la {k} de {n} no está copiada letra por letra")
        sin_comillas = re.sub(r'"[^"]*"', "", t)
        for n in b["pers"]:
            if n not in c["pers"] and re.search(rf"(?<![\w]){re.escape(n)}(?![\w])", sin_comillas):
                err(f"{tag}: aparece {n} en el prompt pero no está en PERSONAJES:")
        if "no subtitles" not in t.lower():
            err(f"{tag}: falta 'No subtitles, no text on screen.'")
        if "say only these" not in t.lower():
            err(f"{tag}: falta 'They say ONLY these two lines, word for word, nothing else; after the last line there is a silent dramatic pause.' (si no, Flow inventa frases)")
        if re.search(r"\bmij[oa]\b", t.lower()):
            err(f"{tag}: no uses 'mija/mijo' (la IA dice 'mi hija')")
        if "keep their fruit heads" not in t.lower():
            err(f"{tag}: falta 'Both characters keep their fruit heads and exact outfits in every frame.'")
        prohibidas = {
            "over-the-shoulder": "varias tomas: Flow pierde las cabezas de fruta",
            "shots": "varias tomas ('shots'): usa UNA sola toma",
            "cuts to": "corte de toma",
            ", then ": "'then' en la cámara = dos tomas",
            "red-faced": "cambia el cuerpo (salió rojo y sin camisa)",
            "shirtless": "cambia la ropa",
            "zoom only on": "deja fuera al otro personaje",
        }
        cam = re.search(r"Camera:(.*?)(Dialogue|$)", t)
        for frase, motivo in prohibidas.items():
            zona = cam.group(1) if frase in (", then ", "shots") and cam else t
            if frase in zona.lower():
                err(f"{tag}: frase prohibida '{frase.strip(', ')}' ({motivo})")
        qs = comillas(t)
        frases_prompt[num] = qs
        if not qs:
            aviso(f"{tag}: no tiene diálogo entre comillas")
        if len(qs) != 2:
            err(f"{tag}: tiene {len(qs)} frases; deben ser exactamente 2 (una por personaje)")
        tot = sum(len(q.split()) for q in qs)
        if qs and not (12 <= tot <= 20):
            err(f"{tag}: el diálogo tiene {tot} palabras; deben ser 12 a 20 para llenar 8 s sin que Flow invente frases")
        for q in qs:
            np = len(q.split())
            if np > MAX_PALABRAS:
                err(f'{tag}: frase de {np} palabras (máx {MAX_PALABRAS}): "{q}"')

    if len(lugares_usados) > 2:
        err(f"episodio: usa {len(lugares_usados)} lugares; máximo 2")

    # --- guion vs prompts ---
    if not gu:
        err("guion: no hay líneas con el formato 01 | NOMBRE: \"frase\"")
    frases_guion = {}
    for num, quien, q in gu:
        frases_guion.setdefault(num, []).append(q)
        if num not in pr:
            err(f"guion: la línea del clip {num} no tiene prompt")
            continue
        if quien not in b["pers"]:
            err(f"guion clip {num}: {quien} no está en la biblia")
        elif quien not in pr[num]["pers"]:
            err(f"guion clip {num}: habla {quien} pero no está en PERSONAJES: del prompt")
        if q not in frases_prompt.get(num, []):
            err(f'guion clip {num}: la frase de {quien} no está igual en el prompt: "{q}"')
    for num, qs in frases_prompt.items():
        for q in qs:
            if q not in frases_guion.get(num, []):
                err(f'clip {num}: la frase "{q}" no está en el guion')

    # --- consistencia y guion de película ---
    fichas = [d.get("ES") for d in b["pers"].values()]
    if any(not f for f in fichas) or len(set(fichas)) != len(fichas):
        err("biblia: cada personaje necesita su línea ES: distinta (ej. ES: the pineapple-headed man)")
    if not 2 <= len(b["pers"]) <= 4:
        err("biblia: usa de 2 a 4 personajes por serie")
    lados = {}
    for num, c in sorted(pr.items()):
        if len(c["pers"]) == 2:
            pareja = frozenset(c["pers"])
            if lados.setdefault(pareja, c["pers"]) != c["pers"]:
                err(f"clip {num}: {' y '.join(c['pers'])} cambiaron de lado; deben quedar igual que antes")
    texto_guion = rutas["guion"].read_text(encoding="utf-8")
    m = re.search(r"^GENERO:\s*(\S+)", texto_guion, re.M)
    if not m:
        err("guion: falta GENERO: (mafia, atraco, misterio, espias, aventura, romance, supervivencia, deporte, terror, comedia)")
    if not re.search(r"^OBJETO:\s*\S+", texto_guion, re.M):
        err("guion: falta OBJETO: (la cosa que mueve la historia: una placa, un mapa, una llave…)")
    todas = [q for _, _, q in gu]
    for num, quien, q in gu:
        if re.search(r"\d", q):
            err(f'guion clip {num}: escribe los números con letras: "{q}"')
    if len(set(todas)) != len(todas):
        err("guion: hay frases repetidas")
    nombres = [n.title() for n in b["pers"]]
    if not any(n.lower() in q.lower() for num, _, q in gu if num == "01" for n in nombres):
        err("guion clip 01: nadie dice el nombre de un personaje; el público no sabrá quién es quién")

    # --- informe ---
    for e in errores:
        print("ERROR:", e)
    for a in avisos:
        print("AVISO:", a)
    if errores:
        print(f"\n{len(errores)} error(es). Corrige antes de gastar créditos.")
        sys.exit(1)
    print(f"\nTODO OK ({len(pr)} clips, {len(avisos)} aviso(s)).")


if __name__ == "__main__":
    main()
