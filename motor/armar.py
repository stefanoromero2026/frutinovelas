#!/usr/bin/env python3
"""Arma el episodio terminado.

Uso: ./fruti.sh armar videos/<serie> ep01 --titulo "La Banda de Don Piña" --capitulo 1 [--letra cine|elegante]
     [--fondo mi-cancion.mp3] [--sin-subtitulos]
Título + clips con subtítulos + "Continuará…", música que baja cuando hablan, efectos y volumen de TikTok (-14 LUFS).
La música es sonidos/cancion-frutinovelas.m4a. Letra: cine (mayúsculas doradas) o elegante (cursiva dorada).

ep01/efectos.txt, una línea por efecto (clip, segundo DENTRO del clip, efecto):
  01 0.0 impacto      # golpea la mesa
Efectos: golpe, impacto, whoosh, latido, brillo, suspenso, cachetada, vidrio
"""
import argparse
import json
import re
import shutil
import sys
import tempfile
import wave
from pathlib import Path
from comun import RAIZ, info, leer_guion, run
from mezcla import guardar, leer, mezclar
from sincronia import comprobar

INTRO, OUTRO = 2.0, 1.8
W, H = 1080, 1920
FPS, HZ = 30, 48000
MPC = HZ // FPS   # muestras de audio por cuadro: exacto, por eso la voz nunca se atrasa
LETRAS = {"cine": ("Cinzel", 128, 118), "elegante": ("Great Vibes", 190, 170)}
COLORES = ["&H0000D7FF&", "&H00FFC864&", "&H00B4B4FF&", "&H0096FF96&"]  # ASS BGR: dorado, celeste, rosa, verde

# Cada efecto: (expresión/filtro lavfi, duración, volumen)
EFECTOS = {
    "golpe": ("aevalsrc='" + "+".join(
        f"gte(t,{t0})*exp(-{dec}*(t-{t0}))*(sin(2*PI*{f}*(t-{t0}))+0.6*sin(4*PI*{f}*(t-{t0}))+0.4*sin(6*PI*{f}*(t-{t0}))+0.2*sin(10*PI*{f}*(t-{t0})))"
        for t0, f, dec in [(0, 73.4, 3), (0.42, 73.4, 3), (0.84, 61.7, 1.1)]) + "':s=48000:d=3.2,lowpass=f=2200,aecho=0.8:0.6:70|140:0.3|0.2", 3.2, 0.55),
    "impacto": ("aevalsrc='sin(2*PI*(58*t-14*t*t))*exp(-2.6*t)':s=48000:d=1.6,lowpass=f=400,aecho=0.8:0.5:90:0.3", 1.6, 1.0),
    "whoosh": ("anoisesrc=color=pink:d=0.7:a=0.8,bandpass=f=1300:width_type=h:w=1900,afade=t=in:d=0.4,afade=t=out:st=0.4:d=0.3", 0.7, 0.30),
    "latido": ("aevalsrc='sin(2*PI*52*mod(t,0.85))*exp(-22*mod(t,0.85))+0.7*gte(mod(t,0.85),0.22)*sin(2*PI*48*(mod(t,0.85)-0.22))*exp(-22*(mod(t,0.85)-0.22))':s=48000:d=3.4,lowpass=f=180", 3.4, 1.0),
    "brillo": ("aevalsrc='" + "+".join(
        f"gte(t,{t0})*0.5*sin(2*PI*{f}*(t-{t0}))*exp(-5*(t-{t0}))" for t0, f in [(0, 1568), (0.08, 2093), (0.16, 2637), (0.24, 3136)]) + "':s=48000:d=1.4,aecho=0.8:0.7:120:0.4", 1.4, 0.25),
    "suspenso": ("aevalsrc='0.6*sin(2*PI*(45+8*t)*t)*min(t/1.5,1)+0.3*sin(2*PI*(90.5+16*t)*t)*min(t/1.5,1)':s=48000:d=3,lowpass=f=600,afade=t=out:st=2.4:d=0.6", 3.0, 0.45),
    "cachetada": ("anoisesrc=color=white:d=0.25:a=1,highpass=f=900,afade=t=out:st=0.02:d=0.22,aecho=0.6:0.4:30:0.25", 0.3, 0.8),
    "vidrio": ("aevalsrc='" + "+".join(
        f"gte(t,{t0})*0.4*sin(2*PI*{f}*(t-{t0}))*exp(-9*(t-{t0}))" for t0, f in [(0, 3520), (0.03, 4186), (0.07, 2960), (0.1, 5274)]) + "':s=48000:d=0.9", 0.9, 0.45),
}


def dur(f):
    return info(f)[0]


def tiene_audio(f):
    return info(f)[3]


def ass_t(s):
    s = max(0, s)
    return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"


def esc(t):
    return t.replace("\\", "").replace("{", "(").replace("}", ")")


def partir(titulo):
    if len(titulo) <= 12 or " " not in titulo:
        return esc(titulo)
    pal = titulo.split()
    mejor = min(range(1, len(pal)), key=lambda i: abs(len(" ".join(pal[:i])) - len(" ".join(pal[i:]))))
    return esc(" ".join(pal[:mejor])) + "\\N" + esc(" ".join(pal[mejor:]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("serie")
    ap.add_argument("ep")
    ap.add_argument("--titulo", required=True)
    ap.add_argument("--capitulo", required=True)
    ap.add_argument("--letra", default="cine", choices=list(LETRAS))
    ap.add_argument("--fondo", help="otra canción en vez de sonidos/cancion-frutinovelas.m4a")
    ap.add_argument("--sin-subtitulos", action="store_true")
    a = ap.parse_args()

    epdir = Path(a.serie).expanduser() / a.ep
    clips = sorted((epdir / "clips").glob("*.mp4"))
    if not clips:
        sys.exit(f"No hay clips en {epdir / 'clips'}")
    out = epdir / f"frutinovela-{a.ep}.mp4"
    tmp = Path(tempfile.mkdtemp(prefix="fruti_"))
    # Imagen y voz se preparan por separado y miden EXACTAMENTE lo mismo (cuadros x 1600 muestras).
    # No juntar clips con audio AAC: cada uno trae un relleno de unos 11 ms y la voz se atrasa más en cada clip.
    VF = f"fps={FPS}:start_time=0,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,tpad=stop_mode=clone:stop=-1,format=yuv420p"
    ENC = ["-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-bf", "0", "-video_track_timescale", "15360"]

    # 1) clips normalizados
    norm, inicios, voces, t = [], [], [], INTRO
    for i, c in enumerate(clips):
        n, w = tmp / f"n{i:02d}.mp4", tmp / f"n{i:02d}.wav"
        cuadros = int(dur(c) * FPS + 0.01)
        run(["-v", "error", "-y", "-i", str(c), "-map", "0:v:0", "-vf", VF, "-frames:v", str(cuadros), *ENC, str(n)])
        fuente_a = ["-i", str(c), "-map", "0:a:0"] if tiene_audio(c) else ["-f", "lavfi", "-i", f"anullsrc=r={HZ}:cl=stereo"]
        run(["-v", "error", "-y", *fuente_a, "-af", f"aresample={HZ}:async=1:first_pts=0,apad,atrim=end_sample={cuadros * MPC}",
             "-ac", "2", "-c:a", "pcm_s16le", str(w)])
        norm.append(n)
        voces.append(w)
        inicios.append(t)
        t += cuadros / FPS
    fin_clips = t
    duracion = [b - a for a, b in zip(inicios, [*inicios[1:], fin_clips])]
    total = fin_clips + OUTRO

    # 2) intro y final congelados
    run(["-v", "error", "-y", "-i", str(norm[0]), "-frames:v", "1", str(tmp / "f0.png")])
    run(["-v", "error", "-y", "-sseof", "-0.1", "-i", str(norm[-1]), "-frames:v", "1", "-update", "1", str(tmp / "fl.png")])
    fr = int(INTRO * 30)
    run(["-v", "error", "-y", "-loop", "1", "-i", str(tmp / "f0.png"),
         "-frames:v", str(fr), "-vf", f"scale={W*2}:{H*2},zoompan=z='1.0+0.0012*on':d={fr}:s={W}x{H}:fps=30,boxblur=12:2,eq=brightness=-0.18:saturation=1.2,format=yuv420p",
         *ENC, str(tmp / "intro.mp4")])
    fo = int(OUTRO * 30)
    run(["-v", "error", "-y", "-loop", "1", "-i", str(tmp / "fl.png"),
         "-frames:v", str(fo), "-vf", f"scale={W*2}:{H*2},zoompan=z='1.0+0.0010*on':d={fo}:s={W}x{H}:fps=30,eq=brightness=-0.08,format=yuv420p",
         *ENC, str(tmp / "outro.mp4")])
    lista = tmp / "lista.txt"
    lista.write_text("".join(f"file '{p.name}'\n" for p in [tmp / "intro.mp4", *norm, tmp / "outro.mp4"]))
    run(["-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lista), "-c", "copy", str(tmp / "base.mp4")])
    with wave.open(str(tmp / "voces.wav"), "wb") as sal:
        sal.setnchannels(2); sal.setsampwidth(2); sal.setframerate(HZ)
        sal.writeframes(bytes(fr * MPC * 4))
        for w in voces:
            with wave.open(str(w), "rb") as ent:
                sal.writeframes(ent.readframes(ent.getnframes()))
        sal.writeframes(bytes(fo * MPC * 4))

    # 3) subtítulos + títulos (ASS)
    audio = {}
    if (epdir / "audio.json").exists():
        audio = json.loads((epdir / "audio.json").read_text(encoding="utf-8"))
    else:
        print("AVISO: no hay audio.json (corre ./fruti.sh escuchar); uso tiempos aproximados del guion")
    guion = leer_guion(epdir / "guion.md")
    color, ev = {}, []
    cap = f"CAPÍTULO {a.capitulo}"
    ev.append(f"Dialogue: 2,{ass_t(0.15)},{ass_t(INTRO - 0.05)},Titulo,,0,0,0,,{{\\fad(350,250)\\t(0,{int(INTRO*1000)},\\fscx112\\fscy112)}}{partir(a.titulo.upper() if a.letra == 'cine' else a.titulo)}")
    ev.append(f"Dialogue: 2,{ass_t(0.7)},{ass_t(INTRO - 0.05)},Capitulo,,0,0,0,,{{\\fad(300,250)}}{cap}")
    if not a.sin_subtitulos:
        for i, c in enumerate(clips):
            n = c.stem
            frases = (audio.get(n) or {}).get("frases")
            if not frases:
                esp = guion.get(n, [])
                d = duracion[i]
                tot = sum(len(x.split()) for _, x in esp) or 1
                t0, frases = 0.3, []
                for q, x in esp:
                    dd = (d - 1) * len(x.split()) / tot
                    frases.append({"ini": t0, "fin": t0 + dd, "quien": q, "texto": x})
                    t0 += dd
            for f in frases:
                q = f.get("quien", "?")
                txt = esc(f.get("texto", ""))
                if q and q != "?":
                    color.setdefault(q, COLORES[len(color) % len(COLORES)])
                    txt = f"{{\\c{color[q]}}}{esc(q.title())}:{{\\c&H00FFFFFF&}} {txt}"
                ini, fin = inicios[i] + f["ini"], min(inicios[i] + f["fin"] + 0.15, inicios[i] + duracion[i])
                ev.append(f"Dialogue: 1,{ass_t(ini)},{ass_t(fin)},Sub,,0,0,0,,{txt}")
    ev.append(f"Dialogue: 2,{ass_t(fin_clips + 0.05)},{ass_t(total)},Fin,,0,0,0,,{{\\fad(300,0)\\t(0,1500,\\fscx108\\fscy108)}}{'CONTINUARÁ...' if a.letra == 'cine' else 'Continuará...'}")
    fuente, tam, tam_fin = LETRAS[a.letra]
    ass = tmp / "subs.ass"
    ass.write_text(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Titulo,{fuente},{tam},&H0037C8F0,&H000000FF,&H00000050,&H96000000,-1,0,0,0,100,100,0,0,1,7,6,5,60,60,0,1
Style: Capitulo,Cinzel,66,&H00FFFFFF,&H000000FF,&H00000000,&H96000000,-1,0,0,0,100,100,6,0,1,4,3,2,60,60,560,1
Style: Sub,Archivo Black,58,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,5,2,2,90,90,380,1
Style: Fin,{fuente},{tam_fin},&H0037C8F0,&H000000FF,&H00000050,&H96000000,-1,0,0,0,100,100,0,0,1,7,6,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n", encoding="utf-8")

    # 4) efectos
    lista_ef = [(0.05, "golpe"), (0.1, "brillo"), (fin_clips + 0.02, "golpe")]
    lista_ef += [(s - 0.35, "whoosh") for s in inicios[1:]]
    efx = epdir / "efectos.txt"
    if efx.exists():
        nums = {c.stem: i for i, c in enumerate(clips)}
        for l in efx.read_text(encoding="utf-8").splitlines():
            l = l.split("#")[0].strip()
            if not l:
                continue
            p = l.split()
            if len(p) < 3 or p[2] not in EFECTOS or p[0].zfill(2) not in nums:
                print("AVISO: línea de efectos ignorada:", l)
                continue
            lista_ef.append((inicios[nums[p[0].zfill(2)]] + float(p[1]), p[2]))
    gen = {}
    for _, nombre in lista_ef:
        if nombre not in gen:
            f = tmp / f"fx_{nombre}.wav"
            run(["-v", "error", "-y", "-f", "lavfi", "-i", EFECTOS[nombre][0], "-ac", "2", "-ar", "48000", str(f)])
            gen[nombre] = f

    # 5) mezcla exacta: voces de Flow + canción (baja cuando hablan) + efectos, y volumen TikTok
    fondo = Path(a.fondo).expanduser().resolve() if a.fondo else RAIZ / "sonidos" / "cancion-frutinovelas.m4a"
    if not fondo.exists():
        print("AVISO: no encontré la canción de fondo:", fondo)
    audio_final = mezclar(leer(tmp / "voces.wav", tmp), leer(fondo, tmp) if fondo.exists() else None,
                          [(tt, leer(gen[nombre], tmp), EFECTOS[nombre][2]) for tt, nombre in lista_ef], tmp)
    guardar(audio_final, tmp / "mezcla.wav")
    shutil.copytree(RAIZ / "letras", tmp / "letras")   # rutas cortas: así también funciona en Windows
    run(["-v", "error", "-y", "-i", "base.mp4", "-i", "mezcla.wav", "-map", "0:v", "-map", "1:a",
         "-vf", "ass=subs.ass:fontsdir=letras", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-bf", "0",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(out.resolve())], cwd=tmp)
    shutil.rmtree(tmp, ignore_errors=True)
    problemas = comprobar(out, clips, inicios)
    if problemas:
        sys.exit("ERROR: el video quedó DESINCRONIZADO, no lo entregues:\n" + "\n".join(problemas))
    print("SINCRONÍA OK: voz e imagen comprobadas en cada clip.")
    print(f"LISTO: {out} ({total:.1f} s) · efectos: {', '.join(f'{n}@{t:.1f}s' for t, n in sorted(lista_ef))}")


if __name__ == "__main__":
    main()
