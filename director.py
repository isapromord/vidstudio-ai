"""
Director de producción — La Mente Observadora
=============================================

Orquesta una producción completa (video largo 16:9 + Shorts 9:16) dentro de
output/<fecha>_<tema>/ y la deja LISTA PARA REVISIÓN. No publica nada.

Flujo (cada etapa queda registrada en manifest.json, así se puede reanudar):

  1. new        -> crea la carpeta y el manifest
  2. (Claude Code escribe guion/guion.json siguiendo el esquema del SKILL)
  3. validate   -> valida el guion            -> PAUSA 1 (esperando_aprobacion)
  4. approve guiones
  5. prompts    -> hoja de escenas + prompts de Flow en inglés (modo manual)
  6. (el usuario genera imágenes clave en Flow -> imagenes/<escena>.png)
  7. approve imagenes                        -> PAUSA 2
  8. (el usuario genera clips en Flow -> clips/<escena>_a.mp4, _b.mp4 ...)
  9. render     -> voz, subtítulos, montaje, miniaturas, copy, REVISION.md

Uso CLI:
  python director.py new "la envidia"
  python director.py validate output/2026-11-06_la-envidia
  python director.py approve  output/2026-11-06_la-envidia guiones
  python director.py prompts  output/2026-11-06_la-envidia
  python director.py status   output/2026-11-06_la-envidia
  python director.py approve  output/2026-11-06_la-envidia imagenes
  python director.py render   output/2026-11-06_la-envidia [--pieza S3] [--placeholders]
  python director.py thumbs   output/2026-11-06_la-envidia [--pieza S3]
  python director.py copy     output/2026-11-06_la-envidia
"""

import argparse
import asyncio
import datetime as dt
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import unicodedata

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
BRANDS_DB = os.path.join(BASE_DIR, "brands_db.json")

BRAND_ID = os.environ.get("VIDSTUDIO_MARCA", "la_mente_observadora")  # --marca o variable; render usa la marca del manifest
FPS = 30
PAUSA_ENTRE_ESCENAS = 0.8      # s de silencio entre escenas (ficha técnica)
COLA_FINAL = 1.5               # s de silencio al final de cada pieza
PALABRAS_POR_SEG = 2.4         # Alonso a -7 %
SEG_POR_CLIP_FLOW = 8.0        # duración típica de un clip de Flow
MAX_RALENTI = 1.5              # máximo estiramiento de un clip (setpts)
# Duración media de plano (ASL) medida en los referentes del nicho (vidIQ, nov-2026):
# largos ~5-8 s por plano, Shorts ~1-1.5 s. Usamos 5.5 s y 2.2 s (imagen + Ken Burns).
N_SHORTS = 7                   # Shorts por producción (1 al día durante una semana)
ASL = {"16:9": 3.5, "9:16": 2.2}   # ritmo rápido (referente 2.5M vistas: cortes de 2.5-3.5 s)
ORO_ASS = "&H0058C1E5"         # #E5C158 en formato ASS (&HAABBGGRR)
# Encuadre de cada imagen extra de una escena, para que cada corte muestre algo distinto.
ENCUADRES = [
    "",
    "Extreme close-up detail of the main subject, shallow depth of field",
    "Wide establishing shot of the same setting, subject small in frame, vast negative space",
    "Low-angle shot from a different side, dramatic gold rim light",
    "Profile angle, cyan backlight, slow drifting embers and dust in the air",
    "Macro texture of weathered marble, cracks and dust caught in a light beam",
]
MOVIMIENTOS = ["in", "der", "out", "izq"]   # Ken Burns alternado por plano

LARGO_PALABRAS = (2200, 2800)
SHORT_PALABRAS = (100, 130)    # ~45-55 s

FORMATOS = {"16:9": (1920, 1080), "9:16": (1080, 1920)}

ESTADOS_ORDEN = ["guiones", "escenas", "imagenes", "clips", "render", "miniaturas", "copy", "revision"]


class DirectorError(Exception):
    """Error con mensaje exacto para mostrar al usuario."""


# ----------------------------------------------------------------- utilidades

def ahora():
    return dt.datetime.now().isoformat(timespec="seconds")


def slugify(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return t[:60] or "tema"


def norm_texto(t):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", t)).strip()


def contar_palabras(t):
    return len(re.findall(r"\w+", t or "", flags=re.UNICODE))


def fmt_tc(seg):
    seg = int(round(seg))
    h, r = divmod(seg, 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def cargar_marca():
    with open(BRANDS_DB, "r", encoding="utf-8") as f:
        db = json.load(f)
    if BRAND_ID not in db:
        raise DirectorError(f"No existe la marca '{BRAND_ID}' en brands_db.json")
    return db[BRAND_ID]


def resolver_carpeta(carpeta):
    """Acepta ruta absoluta, relativa o solo el nombre de la carpeta dentro de output/."""
    candidatos = [carpeta, os.path.join(OUTPUT_DIR, carpeta), os.path.join(BASE_DIR, carpeta)]
    for c in candidatos:
        if os.path.isfile(os.path.join(c, "manifest.json")):
            global BRAND_ID
            try:
                mid = json.load(open(os.path.join(c, "manifest.json"), encoding="utf-8")).get("marca")
                if mid:
                    BRAND_ID = mid  # cada producción se renderiza con su propia marca/voz/idioma
            except (OSError, ValueError):
                pass
            return os.path.abspath(c)
    raise DirectorError(f"No encuentro manifest.json en '{carpeta}' (ni dentro de output/).")


def asegurar_dentro_de_output(ruta):
    real = os.path.realpath(ruta)
    if not real.startswith(os.path.realpath(OUTPUT_DIR) + os.sep):
        raise DirectorError(f"Operación bloqueada: '{ruta}' está fuera de output/.")
    return real


# ------------------------------------------------------------------- manifest

def leer_manifest(carpeta):
    with open(os.path.join(carpeta, "manifest.json"), "r", encoding="utf-8") as f:
        return json.load(f)


def guardar_manifest(carpeta, m):
    m["actualizado"] = ahora()
    tmp = os.path.join(carpeta, "manifest.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    os.replace(tmp, os.path.join(carpeta, "manifest.json"))


def evento(m, texto):
    m.setdefault("historial", []).append({"ts": ahora(), "evento": texto})


def set_etapa(m, etapa, estado, **extra):
    e = m["etapas"].setdefault(etapa, {})
    e["estado"] = estado
    e["ts"] = ahora()
    e.update(extra)


def leer_guion(carpeta):
    ruta = os.path.join(carpeta, "guion", "guion.json")
    if not os.path.isfile(ruta):
        raise DirectorError(f"Falta {ruta}. Escribe primero el guion (ver esquema en el SKILL).")
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        raise DirectorError(f"guion.json no es JSON válido: {e}")


# ---------------------------------------------------------------------- ffmpeg

def _log(carpeta, texto):
    os.makedirs(os.path.join(carpeta, "logs"), exist_ok=True)
    with open(os.path.join(carpeta, "logs", "director.log"), "a", encoding="utf-8") as f:
        f.write(f"[{ahora()}] {texto}\n")


def ffmpeg(carpeta, paso, args, cwd=None):
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + [str(a) for a in args]
    _log(carpeta, f"{paso}: {' '.join(cmd)}")
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=cwd)
    if res.returncode != 0:
        cola = (res.stderr or "").strip()[-1500:]
        _log(carpeta, f"ERROR {paso}: {cola}")
        raise DirectorError(f"ffmpeg falló en '{paso}' (código {res.returncode}):\n{cola}")


def duracion(ruta):
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", ruta],
        capture_output=True, text=True,
    )
    try:
        return float(res.stdout.strip())
    except ValueError:
        raise DirectorError(f"ffprobe no pudo leer la duración de {ruta}: {res.stderr.strip()}")


def md5(ruta):
    h = hashlib.md5()
    with open(ruta, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# --------------------------------------------------------------- estructura

def piezas(guion):
    """Devuelve lista de (pieza_id, formato, datos) — 'largo' primero y luego S1..S7."""
    out = [("largo", "16:9", guion["largo"])]
    for s in guion.get("shorts", []):
        out.append((s["id"], "9:16", s))
    return out


def todas_las_escenas(guion):
    for pid, fmt, datos in piezas(guion):
        for e in datos["escenas"]:
            yield pid, fmt, e


# ----------------------------------------------------------------------- new

def cmd_new(tema, fecha=None):
    fecha = fecha or dt.date.today().isoformat()
    nombre = f"{fecha}_{slugify(tema)}"
    carpeta = os.path.join(OUTPUT_DIR, nombre)
    if os.path.exists(os.path.join(carpeta, "manifest.json")):
        raise DirectorError(f"Ya existe la producción {nombre}. Usa 'status' para reanudarla.")
    for sub in ["guion", "flow", "imagenes", "clips", "trabajo", "largo", "shorts", "copy", "logs"]:
        os.makedirs(os.path.join(carpeta, sub), exist_ok=True)
    m = {
        "version": 1,
        "tema": tema,
        "carpeta": nombre,
        "fecha": fecha,
        "marca": BRAND_ID,
        "modo_flow": "manual",
        "creado": ahora(),
        "etapas": {e: {"estado": "pendiente"} for e in ESTADOS_ORDEN},
        "publicacion": {"estado": "no_iniciada", "nota": "Solo se sube cuando el usuario diga 'publicar'."},
        "historial": [],
    }
    evento(m, f"Producción creada: {tema}")
    guardar_manifest(carpeta, m)
    return carpeta


# ------------------------------------------------------------------ validate

def validar_guion(guion):
    errores, avisos = [], []
    if "largo" not in guion:
        errores.append("Falta el bloque 'largo'.")
        return errores, avisos
    shorts = guion.get("shorts", [])
    if len(shorts) != N_SHORTS:
        avisos.append(f"Se esperan {N_SHORTS} Shorts; hay {len(shorts)}.")

    ids, visuales = {}, {}
    for pid, fmt, datos in piezas(guion):
        for campo in ["titulo", "descripcion", "tags", "hashtags", "miniatura", "escenas"]:
            if campo not in datos:
                errores.append(f"[{pid}] falta el campo '{campo}'.")
        if not datos.get("escenas"):
            continue
        texto = " ".join(e.get("narracion", "") for e in datos["escenas"])
        n = contar_palabras(texto)
        rango = LARGO_PALABRAS if pid == "largo" else SHORT_PALABRAS
        if not (rango[0] <= n <= rango[1]):
            avisos.append(f"[{pid}] {n} palabras (objetivo {rango[0]}-{rango[1]}, ~{n / PALABRAS_POR_SEG:.0f}s).")
        if len(datos.get("titulo", "")) > 100:
            errores.append(f"[{pid}] el título supera 100 caracteres (límite de YouTube).")
        mini = datos.get("miniatura", {})
        if mini and contar_palabras(mini.get("texto", "")) > 5:
            avisos.append(f"[{pid}] el texto de miniatura tiene más de 5 palabras.")
        for e in datos["escenas"]:
            eid = e.get("id")
            if not eid:
                errores.append(f"[{pid}] hay una escena sin 'id'.")
                continue
            if not re.fullmatch(r"[A-Za-z0-9_]+", eid):
                errores.append(f"[{pid}] id de escena inválido '{eid}' (solo letras, números y _).")
            if eid in ids:
                errores.append(f"Escena duplicada: '{eid}' aparece en {ids[eid]} y {pid}.")
            ids[eid] = pid
            for campo in ["narracion", "visual"]:
                if not e.get(campo):
                    errores.append(f"[{eid}] falta '{campo}'.")
            v = norm_texto(e.get("visual"))
            if v:
                if v in visuales:
                    errores.append(f"Visual repetido entre {visuales[v]} y {eid}: cada escena debe ser única (riesgo de desmonetización).")
                visuales[v] = eid
    if guion["largo"].get("escenas"):
        caps = [e for e in guion["largo"]["escenas"] if e.get("capitulo")]
        if len(caps) < 3:
            avisos.append("El largo tiene menos de 3 capítulos marcados (YouTube exige ≥3 para mostrarlos).")
        elif not guion["largo"]["escenas"][0].get("capitulo"):
            errores.append("La primera escena del largo debe tener 'capitulo' (YouTube exige capítulo en 0:00).")
    return errores, avisos


def cmd_validate(carpeta):
    m = leer_manifest(carpeta)
    guion = leer_guion(carpeta)
    errores, avisos = validar_guion(guion)
    if errores:
        set_etapa(m, "guiones", "con_errores", errores=errores, avisos=avisos)
        guardar_manifest(carpeta, m)
        raise DirectorError("El guion tiene errores:\n- " + "\n- ".join(errores))
    resumen = {}
    for pid, fmt, datos in piezas(guion):
        n = contar_palabras(" ".join(e["narracion"] for e in datos["escenas"]))
        resumen[pid] = {"titulo": datos["titulo"], "palabras": n, "seg_estimados": round(n / PALABRAS_POR_SEG),
                        "escenas": len(datos["escenas"])}
    set_etapa(m, "guiones", "esperando_aprobacion", avisos=avisos, resumen=resumen)
    evento(m, "Guion validado — PAUSA 1")
    guardar_manifest(carpeta, m)
    escribir_guion_legible(carpeta, guion)
    return resumen, avisos


def escribir_guion_legible(carpeta, guion):
    """guion/GUION.md: versión cómoda de leer para la PAUSA 1."""
    L = [f"# {guion.get('tema', '')}", ""]
    for pid, fmt, datos in piezas(guion):
        n = contar_palabras(" ".join(e["narracion"] for e in datos["escenas"]))
        L += [f"## {'VIDEO LARGO' if pid == 'largo' else 'SHORT ' + pid} ({fmt}) — {datos['titulo']}",
              f"_{n} palabras · ~{fmt_tc(n / PALABRAS_POR_SEG)}_", ""]
        for e in datos["escenas"]:
            if e.get("capitulo"):
                L += [f"### {e['capitulo']}", ""]
            L += [f"**{e['id']}** — {e['narracion']}", "", f"> Visual: {e['visual']}", ""]
    with open(os.path.join(carpeta, "guion", "GUION.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


# ------------------------------------------------------------------- approve

def cmd_approve(carpeta, etapa):
    m = leer_manifest(carpeta)
    if etapa == "guiones":
        if m["etapas"]["guiones"]["estado"] not in ("esperando_aprobacion", "aprobado"):
            raise DirectorError("Primero valida el guion (comando 'validate').")
    elif etapa == "imagenes":
        if m["etapas"]["escenas"]["estado"] != "listo":
            raise DirectorError("Primero genera la hoja de escenas (comando 'prompts').")
    else:
        raise DirectorError("Solo se aprueban 'guiones' o 'imagenes'.")
    set_etapa(m, etapa, "aprobado")
    evento(m, f"Aprobado: {etapa}")
    guardar_manifest(carpeta, m)


# ------------------------------------------------------------------- prompts

def clips_necesarios(seg):
    return max(1, math.ceil(seg / (SEG_POR_CLIP_FLOW * MAX_RALENTI)))


def planos_necesarios(seg, fmt):
    """Cuántas imágenes (cortes) necesita una escena para llegar al ASL del formato."""
    return max(1, min(len(ENCUADRES) * 2, round(seg / ASL[fmt])))


def escena_animada(pid, e, idx):
    """Flow (créditos) solo en momentos clave: hooks y arranque de capítulo del largo; en Shorts, la 1.ª escena."""
    if pid == "largo":
        return e.get("fase") == "hook" or bool(e.get("capitulo"))
    return idx == 0


def nombre_imagen(eid, k):
    return f"imagenes/{eid}.png" if k == 1 else f"imagenes/{eid}_{k}.png"


def cmd_prompts(carpeta):
    m = leer_manifest(carpeta)
    if m["etapas"]["guiones"]["estado"] != "aprobado":
        raise DirectorError("Los guiones aún no están aprobados (PAUSA 1).")
    guion = leer_guion(carpeta)
    marca = cargar_marca()
    reglas = marca["flow_rules"]

    hoja, total_clips, total_imgs = [], 0, 0
    L = ["# Hoja de escenas — Google Flow", "",
         f"Tema: **{guion.get('tema', m['tema'])}**", "",
         "Cómo funciona:",
         "1. Cada escena se parte en varios **planos** (imágenes) para lograr el ritmo de corte de los canales "
         f"exitosos: ~{ASL['16:9']:.0f} s por plano en el largo y ~{ASL['9:16']:.1f} s en los Shorts.",
         "2. Imágenes → `imagenes/<ID>.png`, `<ID>_2.png`, `<ID>_3.png`… El render les aplica Ken Burns alternado.",
         "3. Solo las escenas marcadas **ANIMAR** llevan un clip de Flow (image-to-video desde `<ID>.png`) → "
         "`clips/<ID>_a.mp4`. Así se gastan créditos solo en hooks y arranques de capítulo.",
         "4. Revisa las imágenes y aprueba (PAUSA 2). Usa siempre el precio en créditos que Flow muestre en ese momento.", ""]
    for pid, fmt, datos in piezas(guion):
        L += [f"## {'VIDEO LARGO' if pid == 'largo' else 'SHORT ' + pid} — formato {fmt}", ""]
        for idx, e in enumerate(datos["escenas"]):
            seg = contar_palabras(e["narracion"]) / PALABRAS_POR_SEG + PAUSA_ENTRE_ESCENAS
            n = planos_necesarios(seg, fmt)
            animar = escena_animada(pid, e, idx)
            total_imgs += n
            total_clips += 1 if animar else 0
            planos = []
            for k in range(1, n + 1):
                enc = ENCUADRES[(k - 1) % len(ENCUADRES)]
                variante = f" {enc}." if enc else ""
                planos.append({"archivo": nombre_imagen(e["id"], k),
                               "prompt": (f"{e['visual']}.{variante} {reglas}. Photorealistic cinematic still, "
                                          f"deep blacks #0B0C10, high detail, no text, no watermark. Aspect ratio {fmt}.")})
            p_vid = (f"{e['visual']}. {reglas}. Camera: slow continuous push-in, zero camera shake, "
                     f"subtle drifting mist and embers. No text. Aspect ratio {fmt}.")
            clips = [f"clips/{e['id']}_a.mp4"] if animar else []
            hoja.append({"pieza": pid, "id": e["id"], "formato": fmt, "seg_estimados": round(seg, 1),
                         "fase": e.get("fase"), "animar": animar, "planos": planos, "clips": clips,
                         "imagen": planos[0]["archivo"], "prompt_imagen": planos[0]["prompt"],
                         "prompt_video": p_vid if animar else None})
            L += [f"### {e['id']}  (~{seg:.0f}s · {n} plano{'s' if n > 1 else ''}"
                  f"{' · ANIMAR' if animar else ''})", ""]
            for p in planos:
                L += [f"- `{p['archivo']}`", "```", p["prompt"], "```"]
            if animar:
                L += [f"- Clip → `{clips[0]}` (desde `{planos[0]['archivo']}`)", "```", p_vid, "```"]
            L.append("")
    L.insert(4, f"Total: **{len(hoja)} escenas · {total_imgs} imágenes · {total_clips} clips animados**.")
    with open(os.path.join(carpeta, "flow", "HOJA_FLOW.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    with open(os.path.join(carpeta, "flow", "prompts.json"), "w", encoding="utf-8") as f:
        json.dump(hoja, f, ensure_ascii=False, indent=2)
    set_etapa(m, "escenas", "listo", escenas=len(hoja), imagenes_estimadas=total_imgs, clips_estimados=total_clips)
    set_etapa(m, "imagenes", "esperando_imagenes")
    set_etapa(m, "clips", "esperando_clips")
    evento(m, f"Hoja de Flow generada: {len(hoja)} escenas, {total_imgs} imágenes, {total_clips} clips")
    guardar_manifest(carpeta, m)
    return len(hoja), total_clips, total_imgs


# -------------------------------------------------------------------- status

def buscar_clips(carpeta, eid):
    d = os.path.join(carpeta, "clips")
    if not os.path.isdir(d):
        return []
    pat = re.compile(rf"^{re.escape(eid)}(_[a-z])?\.(mp4|mov|webm)$", re.IGNORECASE)
    return sorted(os.path.join(d, f) for f in os.listdir(d) if pat.match(f))


def buscar_imagenes(carpeta, eid):
    """Planos de una escena: <ID>.png (plano 1), <ID>_2.png, <ID>_3.png… en orden numérico."""
    d = os.path.join(carpeta, "imagenes")
    if not os.path.isdir(d):
        return []
    pat = re.compile(rf"^{re.escape(eid)}(?:_(\d+))?\.(png|jpg|jpeg|webp)$", re.IGNORECASE)
    hallados = {}
    for f in os.listdir(d):
        mt = pat.match(f)
        if mt:
            hallados.setdefault(int(mt.group(1) or 1), os.path.join(d, f))
    return [hallados[k] for k in sorted(hallados)]


def buscar_imagen(carpeta, eid):
    imgs = buscar_imagenes(carpeta, eid)
    return imgs[0] if imgs else None


def inventario(carpeta, guion):
    inv = []
    for pid, fmt, e in todas_las_escenas(guion):
        imgs = buscar_imagenes(carpeta, e["id"])
        inv.append({"pieza": pid, "id": e["id"], "clips": buscar_clips(carpeta, e["id"]),
                    "imagenes": imgs, "imagen": imgs[0] if imgs else None})
    return inv


def leer_hoja(carpeta):
    p = os.path.join(carpeta, "flow", "prompts.json")
    if not os.path.isfile(p):
        return {}
    with open(p, encoding="utf-8") as f:
        return {h["id"]: h for h in json.load(f)}


def cmd_status(carpeta):
    m = leer_manifest(carpeta)
    lineas = [f"Producción: {m['carpeta']}  (tema: {m['tema']})"]
    for et in ESTADOS_ORDEN:
        lineas.append(f"  {et:<11} {m['etapas'].get(et, {}).get('estado', '?')}")
    lineas.append(f"  publicación {m.get('publicacion', {}).get('estado')}")
    try:
        guion = leer_guion(carpeta)
        inv = inventario(carpeta, guion)
        hoja = leer_hoja(carpeta)
        sin_img = [i["id"] for i in inv if not i["imagen"]]
        hechas = sum(len(i["imagenes"]) for i in inv)
        esperadas = sum(len(h.get("planos", [])) or 1 for h in hoja.values()) if hoja else len(inv)
        incompletas = [i["id"] for i in inv if hoja.get(i["id"]) and
                       len(i["imagenes"]) < len(hoja[i["id"]].get("planos", [1]))]
        lineas.append(f"  imágenes: {hechas}/{esperadas}"
                      + (f" — escenas incompletas: {', '.join(incompletas)}" if incompletas else ""))
        animar = [h["id"] for h in hoja.values() if h.get("animar")] if hoja else [i["id"] for i in inv]
        sin_clip = [eid for eid in animar if not buscar_clips(carpeta, eid)]
        lineas.append(f"  clips animados: {len(animar) - len(sin_clip)}/{len(animar)}"
                      + (f" — faltan: {', '.join(sin_clip)}" if sin_clip else ""))
        if m["etapas"]["clips"]["estado"] != "pendiente":
            set_etapa(m, "clips", "completo" if not sin_clip else "esperando_clips", faltan=sin_clip)
            guardar_manifest(carpeta, m)
    except DirectorError as e:
        lineas.append(f"  guion: {e}")
    return "\n".join(lineas)


# --------------------------------------------------------------------- render

def norm_vf(w, h):
    return f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps={FPS}"


def fades(d):
    return f"fade=t=in:st=0:d=0.5,fade=t=out:st={max(0.0, d - 0.5):.3f}:d=0.5"


def segmento_desde_clips(carpeta, clips, d, w, h, out, tmp_base):
    total = sum(duracion(c) for c in clips)
    factor = min(max(d / total, 1.0), MAX_RALENTI)
    args = []
    for c in clips:
        args += ["-i", c]
    fc = "".join(f"[{i}:v]{norm_vf(w, h)}[v{i}];" for i in range(len(clips)))
    fc += "".join(f"[v{i}]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=1:a=0[c];"
    fc += f"[c]setpts=PTS*{factor:.4f}[o]"
    ffmpeg(carpeta, f"base {os.path.basename(out)}", args + [
        "-filter_complex", fc, "-map", "[o]", "-an", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "18", "-pix_fmt", "yuv420p", "-r", FPS, tmp_base])
    # Si aún falta duración, se repite la base (avisamos en el informe).
    bucle = total * factor < d - 0.05
    ffmpeg(carpeta, f"segmento {os.path.basename(out)}", [
        "-stream_loop", "-1", "-i", tmp_base, "-t", f"{d:.3f}", "-vf", fades(d), "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", FPS, out])
    return {"fuente": "clips", "archivos": [os.path.basename(c) for c in clips],
            "ralenti": round(factor, 2), "bucle": bucle}


def segmento_desde_imagen(carpeta, img, d, w, h, out):
    frames = max(1, math.ceil(d * FPS))
    inc = 0.18 / frames
    vf = (f"scale={w * 2}:{h * 2}:force_original_aspect_ratio=increase,crop={w * 2}:{h * 2},"
          f"zoompan=z='min(zoom+{inc:.6f},1.18)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
          f":d={frames}:s={w}x{h}:fps={FPS},setsar=1,{fades(d)}")
    ffmpeg(carpeta, f"ken burns {os.path.basename(out)}", [
        "-i", img, "-vf", vf, "-frames:v", frames, "-an", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "20", "-pix_fmt", "yuv420p", "-r", FPS, out])
    return {"fuente": "imagen_ken_burns", "archivos": [os.path.basename(img)]}


def segmento_placeholder(carpeta, d, w, h, out, offset):
    bg = os.path.join(ASSETS_DIR, "bg_loop.mp4")
    if not os.path.isfile(bg):
        raise DirectorError(f"No hay clip ni imagen para la escena y falta el placeholder {bg}.")
    ffmpeg(carpeta, f"placeholder {os.path.basename(out)}", [
        "-stream_loop", "-1", "-ss", f"{offset:.2f}", "-i", bg, "-t", f"{d:.3f}",
        "-vf", f"{norm_vf(w, h)},{fades(d)}", "-an", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "22", "-pix_fmt", "yuv420p", "-r", FPS, out])
    return {"fuente": "PLACEHOLDER"}


X264 = ["-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", FPS]


def vf_fundidos(d, fin, fout, fd):
    f = []
    if fin:
        f.append(f"fade=t=in:st=0:d={fd}")
    if fout:
        f.append(f"fade=t=out:st={max(0.0, d - fd):.3f}:d={fd}")
    return f


ANCLAS = [(0.5, 0.5), (0.15, 0.3), (0.85, 0.7), (0.5, 0.2), (0.2, 0.8), (0.8, 0.25)]


def plano_ken_burns(carpeta, img, d, w, h, out, mov, fin, fout, fd, var=0):
    """Un plano fijo con movimiento de cámara: acercar, alejar o paneo (alternado por plano)."""
    F = max(1, round(d * FPS))
    cx, cy = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    z, x = {"in": (f"1+0.15*on/{F}", cx),
            "out": (f"1.15-0.15*on/{F}", cx),
            "der": ("1.12", f"(iw-iw/zoom)*on/{F}"),
            "izq": ("1.12", f"(iw-iw/zoom)*(1-on/{F})")}[mov]
    pre = []
    if var:   # reuso de la misma imagen: recorte más cerrado en otra zona (corte distinto sin imagen nueva)
        ax, ay = ANCLAS[var % len(ANCLAS)]
        k = 1.35 + 0.1 * ((var - 1) % 2)
        pre = [f"crop=iw/{k}:ih/{k}:(iw-iw/{k})*{ax}:(ih-ih/{k})*{ay}"]
    vf = ",".join(pre + [f"scale={w * 2}:{h * 2}:force_original_aspect_ratio=increase,crop={w * 2}:{h * 2}",
                   f"zoompan=z='{z}':x='{x}':y='{cy}':d={F}:s={w}x{h}:fps={FPS}", "setsar=1"]
                  + vf_fundidos(d, fin, fout, fd))
    ffmpeg(carpeta, f"plano {os.path.basename(out)}", ["-i", img, "-vf", vf, "-frames:v", F] + X264 + [out])


def plano_clip(carpeta, clips, d, w, h, out, tmp_base, fin, fout, fd):
    """El clip animado de Flow, ajustado a d (ralentí hasta MAX_RALENTI y, si no basta, bucle)."""
    total = sum(duracion(c) for c in clips)
    factor = min(max(d / total, 1.0), MAX_RALENTI)
    args = []
    for c in clips:
        args += ["-i", c]
    fc = "".join(f"[{i}:v]{norm_vf(w, h)}[v{i}];" for i in range(len(clips)))
    fc += "".join(f"[v{i}]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=1:a=0[c];"
    fc += f"[c]setpts=PTS*{factor:.4f}[o]"
    ffmpeg(carpeta, f"base {os.path.basename(out)}", args + [
        "-filter_complex", fc, "-map", "[o]", "-an", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "18", "-pix_fmt", "yuv420p", "-r", FPS, tmp_base])
    vf = vf_fundidos(d, fin, fout, fd)
    ffmpeg(carpeta, f"plano {os.path.basename(out)}", ["-stream_loop", "-1", "-i", tmp_base, "-t", f"{d:.3f}"]
           + (["-vf", ",".join(vf)] if vf else []) + X264 + [out])
    return total * factor < d - 0.05


def segmento_escena(carpeta, fmt, clips, imgs, d, w, h, out, trabajo, eid, n_plano, fade_inicial=True):
    """Arma una escena con varios planos: clip animado (si hay) + imágenes con Ken Burns alternado.
    Si hay clip, la imagen base <ID>.png ya está dentro del clip y no se repite."""
    fd = 0.5 if fmt == "16:9" else 0.25
    MIN_PLANO = 1.2
    if clips:   # solo se descarta la imagen base exacta <ID>.ext (ya va dentro del clip)
        extras = [m for m in imgs if os.path.splitext(os.path.basename(m))[0].lower() != eid.lower()]
    else:
        extras = imgs
    planos = []                                   # (tipo, material, duración)
    if clips:
        dur_clip = sum(duracion(c) for c in clips) * MAX_RALENTI
        if fmt == "9:16":
            dur_clip = min(dur_clip, ASL[fmt] * 1.6)
        resto = d - dur_clip
        n_img = min(len(extras), int(max(0.0, resto) // MIN_PLANO)) if extras else 0
        if n_img == 0:
            dur_clip = d
        planos.append(("clip", clips, dur_clip))
        for im in extras[:n_img]:
            planos.append(("img", im, (d - dur_clip) / n_img))
    else:
        n_img = max(1, min(max(len(extras), round(d / ASL[fmt])), int(d // MIN_PLANO)))
        for i in range(n_img):   # si faltan imágenes, se reusan con recortes distintos
            planos.append(("img", (extras[i % len(extras)], i // len(extras)), d / n_img))

    # Duraciones en fotogramas enteros (sin deriva acumulada respecto a la voz).
    cum, prev, ajust = 0.0, 0, []
    for tipo, mat, dk in planos:
        cum += dk
        fr = round(cum * FPS)
        ajust.append((tipo, mat, max(1, fr - prev) / FPS))
        prev = fr
    planos = ajust

    partes, bucle = [], False
    for k, (tipo, mat, dk) in enumerate(planos):
        p = os.path.join(trabajo, f"plano_{eid}_{k + 1}.mp4")
        fin, fout = (k == 0 and fade_inicial), (k == len(planos) - 1)
        if tipo == "clip":
            bucle = plano_clip(carpeta, mat, dk, w, h, p, os.path.join(trabajo, f"base_{eid}.mp4"), fin, fout, fd)
        else:
            im, var = mat if isinstance(mat, tuple) else (mat, 0)
            plano_ken_burns(carpeta, im, dk, w, h, p, MOVIMIENTOS[(n_plano + k) % len(MOVIMIENTOS)], fin, fout, fd, var)
        partes.append(p)
    if len(partes) == 1:
        shutil.move(partes[0], out)
    else:
        lst = os.path.join(trabajo, f"planos_{eid}.txt")
        with open(lst, "w", encoding="utf-8") as f:
            f.writelines(f"file '{q.replace(os.sep, '/')}'\n" for q in partes)
        ffmpeg(carpeta, f"escena {eid}", ["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])
    usados = ([os.path.basename(c) for c in clips] if clips else []) + \
             [os.path.basename(m[0] if isinstance(m, tuple) else m) for t, m, _ in planos if t == "img"]
    return {"fuente": "clip+imagenes" if clips and len(planos) > 1 else ("clips" if clips else "imagenes"),
            "archivos": usados, "planos": len(planos), "bucle": bucle}


def voz_escenas(carpeta, pid, escenas, marca, trabajo):
    import engine  # import diferido: carga edge-tts / whisper solo al renderizar
    v = marca["voice"]
    silencio = os.path.join(trabajo, "silencio.wav")
    cola = os.path.join(trabajo, "cola.wav")
    es_short = str(pid).upper().startswith("S")
    pausa_s = 0.3 if es_short else PAUSA_ENTRE_ESCENAS   # Shorts <=55 s
    cola_s = 0.5 if es_short else COLA_FINAL
    for ruta, seg in ((silencio, pausa_s), (cola, cola_s)):
        ffmpeg(carpeta, "silencio", ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", seg,
                                     "-acodec", "pcm_s16le", ruta])
    lista, tiempos, t = [], [], 0.0
    for i, e in enumerate(escenas):
        wav = os.path.join(trabajo, f"voz_{e['id']}.wav")
        try:
            asyncio.run(engine.synthesize_voice(e["narracion"], wav, voice=v["name"], rate=v["rate"], pitch=v["pitch"]))
        except Exception as ex:
            raise DirectorError(f"edge-tts falló en la escena {e['id']}: {type(ex).__name__}: {ex}")
        pausa = cola if i == len(escenas) - 1 else silencio
        d = duracion(wav) + (cola_s if i == len(escenas) - 1 else pausa_s)
        tiempos.append({"id": e["id"], "inicio": round(t, 2), "duracion": round(d, 3)})
        t += d
        lista += [wav, pausa]
    lst = os.path.join(trabajo, "voz_lista.txt")
    with open(lst, "w", encoding="utf-8") as f:
        f.writelines(f"file '{p.replace(os.sep, '/')}'\n" for p in lista)
    voz = os.path.join(trabajo, "voz.wav")
    ffmpeg(carpeta, f"voz {pid}", ["-f", "concat", "-safe", "0", "-i", lst, "-acodec", "pcm_s16le", voz])
    return voz, tiempos


def t_ass(sec):
    sec = max(0.0, sec)
    cs = int(round(sec * 100))
    return f"{cs // 360000:d}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def ass_texto(s):
    return s.replace("{", "(").replace("}", ")").replace("\n", " ")


def _norm_pal(w):
    import unicodedata
    w = unicodedata.normalize("NFD", w.lower())
    return re.sub(r"[^a-z0-9ñ]", "", "".join(c for c in w if unicodedata.category(c) != "Mn"))


def corregir_con_guion(lineas, narracion):
    """Alinea las palabras de Whisper con el guion y reemplaza las mal oídas
    (ej. 'ENTUESAS ACEDER' -> 'EMPIEZAS A CEDER'). lineas: textos con posibles etiquetas {..}."""
    import difflib
    guion = narracion.split()
    gn = [_norm_pal(w) for w in guion]
    toks = []
    partes = []
    for li, l in enumerate(lineas):
        pl = re.split(r"(\s+)", l)
        partes.append(pl)
        for pi, t in enumerate(pl):
            if t.strip() and _norm_pal(re.sub(r"\{[^}]*\}", "", t)):
                toks.append((li, pi))
    wn = [_norm_pal(re.sub(r"\{[^}]*\}", "", partes[li][pi])) for li, pi in toks]
    sm = difflib.SequenceMatcher(None, wn, gn, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            # misma palabra sin tilde en Whisper (TU -> TÚ): tomar la grafía del guion
            for k in range(i2 - i1):
                li, pi = toks[i1 + k]
                t = partes[li][pi]
                g = re.sub(r"[^\wáéíóúüñÁÉÍÓÚÜÑ]", "", guion[j1 + k]).upper()
                core = re.search(r"[^\W\d_]+", re.sub(r"\{[^}]*\}", "", t))
                if g and core and core.group(0).upper() != g and _norm_pal(core.group(0)) == _norm_pal(g):
                    partes[li][pi] = t.replace(core.group(0), g, 1) if core.group(0) in t else t
            continue
        if op != "replace":
            continue
        a, b = "".join(wn[i1:i2]), "".join(gn[j1:j2])
        if difflib.SequenceMatcher(None, a, b).ratio() < 0.45:
            continue
        nw, ns = i2 - i1, j2 - j1
        for k in range(nw):
            if nw > ns:
                lo, hi = (k, k + 1) if k < ns else (0, 0)
            else:
                lo, hi = (k * ns) // nw, ((k + 1) * ns) // nw
            nuevo = " ".join(guion[j1 + lo:j1 + hi])
            li, pi = toks[i1 + k]
            t = partes[li][pi]
            pre = re.match(r"^(\{[^}]*\})*", t).group(0)
            post = re.search(r"(\{[^}]*\})*$", t).group(0)
            nuevo = nuevo.upper()
            partes[li][pi] = pre + nuevo + post
    return ["".join(pl) for pl in partes]


def subtitulos(carpeta, voz, fmt, trabajo, datos=None, tiempos=None):
    """Subtítulos de engine.py + capa de marca: palabra clave en oro #E5C158, pop-in en Shorts,
    banner de gancho los primeros segundos y tarjetas de capítulo en el largo."""
    import engine
    ass = os.path.join(trabajo, "subs.ass")
    srt = os.path.join(trabajo, "subs.srt")
    try:
        engine.generate_subtitles_whisper(voz, ass, srt, language=cargar_marca().get("idioma", "es"))
    except Exception as ex:
        raise DirectorError(f"faster-whisper falló al generar subtítulos: {type(ex).__name__}: {ex}")
    with open(ass, "r", encoding="utf-8") as f:
        txt = f.read()
    if datos and datos.get("escenas"):
        nar = " ".join(e.get("narracion", "") for e in datos["escenas"])
        L = txt.split("\n")
        idx = [i for i, l in enumerate(L) if l.startswith("Dialogue:") and ",Default," in l]
        cab = [re.match(r"^((?:[^,]*,){9})(.*)$", L[i]) for i in idx]
        nuevo = corregir_con_guion([m.group(2) for m in cab], nar)
        for i, m, t in zip(idx, cab, nuevo):
            L[i] = m.group(1) + t
        txt = "\n".join(L)
        try:
            with open(srt, "r", encoding="utf-8") as f:
                S = f.read().split("\n")
            ti = [i for i, l in enumerate(S) if l.strip() and not l.strip().isdigit() and "-->" not in l]
            for i, t in zip(ti, corregir_con_guion([S[i] for i in ti], nar)):
                S[i] = t
            with open(srt, "w", encoding="utf-8") as f:
                f.write("\n".join(S))
        except OSError:
            pass
    txt = txt.replace(r"{\c&H0000D7FF&}", r"{\c" + ORO_ASS + "&}").replace(r"{\c&H00FFFFFF&}", r"{\r}")
    if fmt == "16:9":
        txt = txt.replace("PlayResX: 1080", "PlayResX: 1920").replace("PlayResY: 1920", "PlayResY: 1080")
        estilos = [
            "Style: Default,Impact,86,&H0000E6FF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,2,0,1,7,3,2,120,120,80,1",
            f"Style: Hook,Georgia,68,{ORO_ASS},&H000000FF,&H00000000,&H96000000,-1,0,0,0,100,100,4,0,1,4,0,8,120,120,90,1",
            f"Style: Card,Georgia,60,{ORO_ASS},&H000000FF,&H00000000,&H96000000,-1,0,0,0,100,100,6,0,1,4,0,8,120,120,90,1",
            # Titulo por tecnica (canales de referencia): blanco sobre caja roja.
            "Style: Title,Impact,92,&H00FFFFFF,&H000000FF,&H001414C8,&H001414C8,0,0,0,0,100,100,3,0,3,18,0,8,120,120,70,1",
        ]
    else:
        estilos = [
            # Centrado vertical (MarginV 860): zona más leída en Shorts y fuera de la UI de YouTube.
            "Style: Default,Impact,96,&H0000E6FF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,2,0,1,9,4,2,50,50,860,1",
            f"Style: Hook,Georgia,78,{ORO_ASS},&H000000FF,&H00000000,&H96000000,-1,0,0,0,100,100,4,0,1,5,0,8,80,80,300,1",
        ]
    txt = re.sub(r"^(Dialogue: [^,]*,[^,]*,[^,]*,Default,(?:[^,]*,){5})",
                 lambda mt: mt.group(1) + r"{\fscx80\fscy80\t(0,90,\fscx100\fscy100)}",
                 txt, flags=re.MULTILINE)
    txt = re.sub(r"^Style: Default,.*$", "\n".join(estilos).replace("\\", "\\\\"), txt, flags=re.MULTILINE)

    extra = []
    if datos:
        gancho = (datos.get("miniatura") or {}).get("texto")
        if gancho:
            fin = 3.5 if fmt == "9:16" else 4.0
            extra.append(f"Dialogue: 1,{t_ass(0.15)},{t_ass(fin)},Hook,,0,0,0,,"
                         r"{\fad(150,300)}" + ass_texto(gancho.upper()))
        if fmt == "16:9" and tiempos:
            ini = {t["id"]: t["inicio"] for t in tiempos}
            for i, e in enumerate(datos.get("escenas", [])):
                if i and e.get("capitulo") and e["id"] in ini:
                    t0 = ini[e["id"]] + 0.2
                    extra.append(f"Dialogue: 1,{t_ass(t0)},{t_ass(t0 + 3.2)},Title,,0,0,0,,"
                                 r"{\fad(120,300)\fscx70\fscy70\t(0,150,\fscx100\fscy100)}"
                                 + ass_texto(e["capitulo"].upper()))
    if extra:
        txt = txt.rstrip("\n") + "\n" + "\n".join(extra) + "\n"
    with open(ass, "w", encoding="utf-8") as f:
        f.write(txt)
    return ass, srt


def render_pieza(carpeta, pid, fmt, datos, marca, permitir_placeholders, offset_base=0.0):
    w, h = FORMATOS[fmt]
    destino = os.path.join(carpeta, "largo" if pid == "largo" else "shorts")
    trabajo = os.path.join(carpeta, "trabajo", pid)
    if os.path.isdir(trabajo):
        shutil.rmtree(asegurar_dentro_de_output(trabajo))
    os.makedirs(trabajo, exist_ok=True)
    escenas = datos["escenas"]

    faltan = [e["id"] for e in escenas if not buscar_clips(carpeta, e["id"]) and not buscar_imagenes(carpeta, e["id"])]
    if faltan and not permitir_placeholders:
        raise DirectorError(f"[{pid}] faltan clips o imágenes para: {', '.join(faltan)}. "
                            "Déjalos en clips/ o imagenes/, o usa --placeholders para una prueba.")

    voz, tiempos = voz_escenas(carpeta, pid, escenas, marca, trabajo)
    ass, srt = subtitulos(carpeta, voz, fmt, trabajo, datos, tiempos)

    segs, detalle, n_plano = [], {}, 0
    for i, (e, tm) in enumerate(zip(escenas, tiempos)):
        out = os.path.join(trabajo, f"seg_{e['id']}.mp4")
        clips = buscar_clips(carpeta, e["id"])
        imgs = buscar_imagenes(carpeta, e["id"])
        if i == 0 and fmt == "9:16":
            # Opción B automática: la miniatura vertical con gancho y caja de contraste se inserta
            # como primer plano del Short (fotograma 0) para que YouTube la tome como portada por defecto.
            mini_portada = os.path.join(destino, f"{pid}_miniatura.jpg")
            if os.path.isfile(mini_portada):
                imgs = [mini_portada] + [im for im in imgs if os.path.abspath(im) != os.path.abspath(mini_portada)]
        if clips or imgs:
            # En Shorts el primer fotograma ya muestra imagen (sin fundido desde negro): retiene el swipe.
            info = segmento_escena(carpeta, fmt, clips, imgs, tm["duracion"], w, h, out, trabajo, e["id"],
                                   n_plano, fade_inicial=not (i == 0 and fmt == "9:16"))
            n_plano += info["planos"]
        else:
            info = segmento_placeholder(carpeta, tm["duracion"], w, h, out, (offset_base + i * 3.7) % 15)
        detalle[e["id"]] = {**info, **tm}
        segs.append(out)

    lst = os.path.join(trabajo, "video_lista.txt")
    with open(lst, "w", encoding="utf-8") as f:
        f.writelines(f"file '{s.replace(os.sep, '/')}'\n" for s in segs)
    mudo = os.path.join(trabajo, "video_mudo.mp4")
    ffmpeg(carpeta, f"concat {pid}", ["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", mudo])

    total = duracion(voz)
    musica = os.path.join(ASSETS_DIR, "bg_dark.mp3")
    boom = os.path.join(ASSETS_DIR, "sfx_boom.mp3")
    whoosh = os.path.join(ASSETS_DIR, "sfx_whoosh.mp3")
    for a in (musica, boom, whoosh):
        if not os.path.isfile(a):
            raise DirectorError(f"Falta el audio {a}.")
    nombre = "largo_16x9.mp4" if pid == "largo" else f"{pid}_9x16.mp4"
    final = os.path.join(destino, nombre)
    # Whoosh en cada titulo de tecnica (largo) y al abrir el video.
    wt = [0.0] + [t["inicio"] + 0.05 for i, (e, t) in enumerate(zip(escenas, tiempos))
                  if i and e.get("capitulo") and fmt == "16:9"]
    nw = len(wt)
    fc = ("[0:v]subtitles=subs.ass[v];"
          "[1:a]volume=1.0[vo];"
          f"[2:a]volume=0.35,afade=t=in:d=2,afade=t=out:st={max(0, total - 3):.2f}:d=3[mu];"
          "[3:a]volume=0.30[sx];"
          f"[4:a]volume=0.55,asplit={nw}" + "".join(f"[w{i}]" for i in range(nw)) + ";"
          + "".join(f"[w{i}]adelay={int(x * 1000)}|{int(x * 1000)}[x{i}];" for i, x in enumerate(wt))
          + "[vo][mu][sx]" + "".join(f"[x{i}]" for i in range(nw))
          + f"amix=inputs={3 + nw}:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=7[a]")
    ffmpeg(carpeta, f"montaje final {pid}", [
        "-i", mudo, "-i", voz, "-stream_loop", "-1", "-i", musica, "-i", boom, "-i", whoosh,
        "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-r", FPS,
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final], cwd=trabajo)
    shutil.copyfile(srt, os.path.join(destino, nombre.replace(".mp4", ".srt")))

    return {"archivo": os.path.relpath(final, carpeta).replace(os.sep, "/"),
            "duracion": round(duracion(final), 2), "formato": fmt, "escenas": detalle,
            "placeholders": [k for k, v in detalle.items() if v["fuente"] == "PLACEHOLDER"],
            "bucles": [k for k, v in detalle.items() if v.get("bucle")],
            "ts": ahora()}


def comprobar_clips_unicos(carpeta, guion, pieza=None):
    vistos = {}
    for i in inventario(carpeta, guion):
        if pieza and i["pieza"] != pieza:
            continue
        for c in i["clips"] + list(i.get("imagenes") or ([i["imagen"]] if i["imagen"] else [])):
            h = md5(c)
            if h in vistos and vistos[h][0] != i["id"]:
                raise DirectorError(f"El mismo archivo está en dos escenas: {vistos[h][1]} y {os.path.basename(c)}. "
                                    "Cada escena necesita su propio material (YouTube penaliza contenido repetido).")
            vistos[h] = (i["id"], os.path.basename(c))


def verify_render_qa(carpeta, pid, final_mp4, fmt):
    """QA automático post-render: duración, LUFS y 4 fotogramas de control."""
    import whisper_remotion_bridge as wrb
    trabajo = os.path.join(carpeta, "trabajo", pid)
    qa_dir = os.path.join(trabajo, "qa_frames")
    os.makedirs(qa_dir, exist_ok=True)
    dur = duracion(final_mp4)
    lufs = wrb.measure_lufs(final_mp4)
    stamps = [max(0.5, dur * f) for f in (0.08, 0.35, 0.65, 0.88)]
    frames = []
    for idx, ts in enumerate(stamps, 1):
        out_png = os.path.join(qa_dir, f"qa_{idx}.png")
        ffmpeg(carpeta, f"qa frame {pid} #{idx}", ["-ss", f"{ts:.2f}", "-i", final_mp4, "-frames:v", "1", out_png])
        frames.append(os.path.relpath(out_png, carpeta).replace(os.sep, "/"))
    warnings = []
    if fmt == "9:16" and dur > 56.0:
        warnings.append(f"Short dura {dur:.1f}s (>56s)")
    if fmt == "16:9" and dur < 30.0:
        warnings.append(f"Largo demasiado corto ({dur:.1f}s)")
    lufs_i = float(lufs["input_i"])
    if not (-15.5 <= lufs_i <= -12.5):
        warnings.append(f"LUFS fuera de rango óptimo (-14±1.5): {lufs_i:.2f}")
    return {"duracion": round(dur, 2), "lufs": lufs_i, "true_peak": float(lufs["input_tp"]), "frames": frames, "warnings": warnings}


def render_pieza_remotion(carpeta, pid, fmt, datos, marca):
    """Renderiza una pieza (16:9 o 9:16) usando el motor híbrido Remotion v2."""
    import script_dna
    import whisper_remotion_bridge as wrb

    plan_path = os.path.join(carpeta, "guion", "scene_plan.json")
    if not os.path.isfile(plan_path):
        script_dna.plan_production(carpeta)
    with open(plan_path, encoding="utf-8") as f:
        scene_plan = json.load(f)

    destino = os.path.join(carpeta, "largo" if pid == "largo" else "shorts")
    trabajo = os.path.join(carpeta, "trabajo", pid)
    if os.path.isdir(trabajo):
        shutil.rmtree(asegurar_dentro_de_output(trabajo))
    os.makedirs(trabajo, exist_ok=True)
    os.makedirs(destino, exist_ok=True)

    escenas_plan = scene_plan.get("piezas", {}).get(pid, {}).get("escenas", [])
    mini_portada = os.path.join(destino, f"{pid}_miniatura.jpg") if fmt == "9:16" else None

    bundle = wrb.prepare_remotion_bundle(
        production_id=os.path.basename(carpeta),
        piece_id=pid,
        fmt=fmt,
        marca=marca,
        escenas_guion=datos["escenas"],
        escenas_plan=escenas_plan,
        work_dir=trabajo,
        base_prod_dir=carpeta,
        short_cover_abs=mini_portada if (mini_portada and os.path.isfile(mini_portada)) else None,
    )

    comp_id = "StoicLong16x9" if fmt == "16:9" else "StoicShort9x16"
    nombre = "largo_16x9.mp4" if pid == "largo" else f"{pid}_9x16.mp4"
    final = os.path.join(destino, nombre)
    remotion_dir = os.path.join(BASE_DIR, "remotion-engine")
    npx_bin = "npx.cmd" if os.name == "nt" else "npx"
    cmd = [
        npx_bin, "remotion", "render", comp_id, final,
        "--props=./public/active_render/remotion_props.json",
    ]
    _log(carpeta, f"remotion render {pid}: {' '.join(cmd)}")
    res = subprocess.run(cmd, cwd=remotion_dir, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise DirectorError(f"Remotion falló en '{pid}' ({res.returncode}):\n{(res.stderr or res.stdout)[-1500:]}")

    qa = verify_render_qa(carpeta, pid, final, fmt)
    detalle = {t["id"]: {"fuente": "remotion_hybrid", **t} for t in bundle["timings"]}
    return {
        "archivo": os.path.relpath(final, carpeta).replace(os.sep, "/"),
        "duracion": qa["duracion"],
        "formato": fmt,
        "engine": "remotion",
        "lufs": qa["lufs"],
        "true_peak": qa["true_peak"],
        "qa_frames": qa["frames"],
        "qa_warnings": qa["warnings"],
        "escenas": detalle,
        "placeholders": [],
        "bucles": [],
        "ts": ahora(),
    }


def cmd_package(carpeta):
    """Módulo 4 — PAUSA ÚNICA (2 min): genera scene_plan.json, miniaturas v2 y PAUSA_UNICA.md."""
    import script_dna
    plan_path = os.path.join(carpeta, "guion", "scene_plan.json")
    if not os.path.isfile(plan_path):
        script_dna.plan_production(carpeta)
    with open(plan_path, encoding="utf-8") as f:
        plan = json.load(f)
    guion = leer_guion(carpeta)
    thumbs = cmd_thumbs(carpeta)
    largo = guion["largo"]
    hook_txt = " ".join(e.get("narracion", "") for e in largo["escenas"][:2])[:420]
    md = [
        f"# ✋ PAUSA ÚNICA DE APROBACIÓN (2 min) — {guion['tema']}",
        "",
        "Aprueba estos 3 puntos y el sistema renderiza y programa todo en automático:",
        "",
        "## 1. Títulos candidatos (elige o confirma el principal)",
        f"- **Principal:** `{largo['titulo']}`",
    ] + [f"- Alternativa: {t}" for t in largo.get("titulo_opciones", [])[:4]] + [
        "",
        "## 2. Gancho 0–30 segundos",
        f"> {hook_txt}...",
        "",
        "## 3. Miniaturas v2 y presupuesto de Imágenes Hero",
        f"- **Imágenes Hero requeridas:** `{len(plan.get('hero_scenes', []))}` (en vez de ~434): `{', '.join(plan.get('hero_scenes', []))}`",
        f"- **Hoja de prompts Hero:** `flow/HOJA_HERO_V2.md`",
    ] + [f"- `{pid}`: `{info['archivo']}`" for pid, info in thumbs.items()] + [
        "",
        "---",
        "Cuando estés listo: `python director.py render <carpeta> --engine remotion`",
    ]
    out_md = os.path.join(carpeta, "PAUSA_UNICA.md")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    return out_md


def cmd_render(carpeta, pieza=None, permitir_placeholders=False, engine_mode="auto"):
    m = leer_manifest(carpeta)
    if m["etapas"]["guiones"]["estado"] != "aprobado":
        raise DirectorError("Los guiones no están aprobados (PAUSA 1).")
    use_remotion = (
        engine_mode == "remotion"
        or (engine_mode == "auto" and os.path.isfile(os.path.join(carpeta, "guion", "scene_plan.json")))
    )
    if not use_remotion and m["etapas"]["imagenes"]["estado"] != "aprobado" and not permitir_placeholders:
        raise DirectorError("Las imágenes clave no están aprobadas (PAUSA 2).")
    guion = leer_guion(carpeta)
    marca = cargar_marca()
    if not use_remotion:
        comprobar_clips_unicos(carpeta, guion, pieza=pieza)

    lista = [p for p in piezas(guion) if pieza in (None, p[0])]
    if not lista:
        raise DirectorError(f"No existe la pieza '{pieza}'. Usa largo o S1..S{N_SHORTS}.")
    render = m["etapas"]["render"].get("piezas", {})
    set_etapa(m, "render", "en_curso", piezas=render)
    guardar_manifest(carpeta, m)
    for n, (pid, fmt, datos) in enumerate(lista):
        print(f"→ Renderizando {pid} ({fmt}) [engine={'remotion' if use_remotion else 'ffmpeg'}]...", flush=True)
        try:
            if use_remotion:
                render[pid] = render_pieza_remotion(carpeta, pid, fmt, datos, marca)
            else:
                render[pid] = render_pieza(carpeta, pid, fmt, datos, marca, permitir_placeholders, offset_base=n * 2.3)
        except DirectorError:
            m = leer_manifest(carpeta)
            set_etapa(m, "render", "error", piezas=render, pieza_fallida=pid)
            guardar_manifest(carpeta, m)
            raise
        m = leer_manifest(carpeta)
        set_etapa(m, "render", "en_curso", piezas=render)
        evento(m, f"Render listo: {pid} ({'remotion' if use_remotion else 'ffmpeg'})")
        guardar_manifest(carpeta, m)

    m = leer_manifest(carpeta)
    completos = all(p[0] in render for p in piezas(guion))
    set_etapa(m, "render", "listo" if completos else "parcial", piezas=render)
    guardar_manifest(carpeta, m)
    cmd_thumbs(carpeta, pieza)
    cmd_copy(carpeta)
    escribir_revision(carpeta)
    return render


# ----------------------------------------------------------------- miniaturas

def _fuente(size):
    from PIL import ImageFont
    for p in ("C:/Windows/Fonts/impact.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _envolver(palabras, fuente, ancho_max):
    lineas, actual = [], []
    for p in palabras:
        prueba = " ".join(actual + [p])
        if actual and fuente.getlength(prueba) > ancho_max:
            lineas.append(actual)
            actual = [p]
        else:
            actual.append(p)
    if actual:
        lineas.append(actual)
    return lineas


def _dos_lineas(palabras, clave):
    """Reparte el texto en 1-3 líneas equilibradas; la línea con la palabra clave va primero (lleva la caja amarilla)."""
    n = len(palabras)
    if n <= 2:
        return [palabras[i:i + 1] for i in range(n)] if n == 2 else [palabras]
    mejor = None
    for corte in range(1, n):
        l1, l2 = palabras[:corte], palabras[corte:]
        dif = abs(len(" ".join(l1)) - len(" ".join(l2)))
        if mejor is None or dif < mejor[0]:
            mejor = (dif, [l1, l2])
    return mejor[1]


def crear_miniatura_lateral(fondo, lineas, salida, clave=-1, zoom=1.4, fx=0.5, fy=0.2, figura_izq=True):
    """16:9 con el patrón de las miniaturas top del nicho (estudio 2026-12-02: FrnvSaw9qSY 2.5M, yByI5qv30Sw 1.1M,
    vvh6RV-1wf0 1M, TJ8XmXuHL04 470K, dcRKRP7jKC0 284K): fondo negro, figura grande a un lado con luz dramática
    que se funde en negro, y al otro lado 2-4 líneas ENORMES con una promesa/emoción hacia "tú"
    ("HAZ QUE TU AUSENCIA DUELA", "SÉ FRÍO CON QUIEN TE DESPRECIA"). La línea `clave` va en amarillo; el resto blanco.
    Nunca repetir el título; nunca franja arriba. (fx, fy) = posición del rostro en la imagen, 0-1."""
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
    W, H = 1920, 1080
    PW = 1020                                   # ancho del panel de la figura
    img = Image.new("RGB", (W, H), (6, 6, 8))
    im = Image.open(fondo).convert("RGB")
    esc = max(PW * zoom / im.width, H / im.height)
    im = im.resize((math.ceil(im.width * esc), math.ceil(im.height * esc)), Image.LANCZOS)
    x0 = int(min(max(im.width * fx - PW / 2, 0), im.width - PW))
    y0 = int(min(max(im.height * fy - H * 0.40, 0), im.height - H))
    fig = im.crop((x0, y0, x0 + PW, y0 + H))
    fig = ImageEnhance.Contrast(ImageEnhance.Brightness(fig).enhance(1.18)).enhance(1.32)
    fig = ImageEnhance.Color(fig).enhance(1.15)
    fig = fig.filter(ImageFilter.UnsharpMask(radius=3, percent=90, threshold=2))
    # se funde en negro hacia el lado del texto
    mask = Image.new("L", (PW, H), 255)
    md = ImageDraw.Draw(mask)
    ini = int(PW * 0.62)
    for x in range(ini, PW):
        v = int(255 * (1 - (x - ini) / (PW - ini)) ** 1.6)
        md.line([(x if figura_izq else PW - 1 - x, 0), (x if figura_izq else PW - 1 - x, H)], fill=v)
    px = 0 if figura_izq else W - PW
    img.paste(fig, (px, 0), mask)
    # texto: cada línea al mayor tamaño que quepa; la clave un poco más grande
    tx0, tx1 = (900, W - 60) if figura_izq else (60, W - 900)
    ancho = tx1 - tx0
    draw = ImageDraw.Draw(img)
    lineas = [l.upper() for l in lineas]
    fuentes = []
    for i, l in enumerate(lineas):
        tope = 300 if i == (clave % len(lineas)) else 210
        s = tope
        while s > 60 and _fuente(s).getlength(l) > ancho:
            s -= 4
        fuentes.append(_fuente(s))
    alto = [f.getbbox(l)[3] - f.getbbox(l)[1] for f, l in zip(fuentes, lineas)]
    gap = 26
    y = (H - (sum(alto) + gap * (len(lineas) - 1))) / 2
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sombra)
    pos = []
    for i, (f, l, a) in enumerate(zip(fuentes, lineas, alto)):
        lw = f.getlength(l)
        x = tx0 + (ancho - lw) / 2
        yy = y - f.getbbox(l)[1]
        pos.append((x, yy, f, l, i))
        sd.text((x + 8, yy + 10), l, font=f, fill=(0, 0, 0, 220))
        y += a + gap
    img = Image.alpha_composite(img.convert("RGBA"), sombra.filter(ImageFilter.GaussianBlur(10))).convert("RGB")
    draw = ImageDraw.Draw(img)
    for x, yy, f, l, i in pos:
        color = (255, 226, 0) if i == (clave % len(lineas)) else (255, 255, 255)
        draw.text((x, yy), l, font=f, fill=color, stroke_width=7, stroke_fill=(0, 0, 0))
    img.save(salida, "JPEG", quality=92)
    return salida


def crear_portada_short(fondo, lineas, salida, clave=-1, zoom=1.0, fx=0.5, fy=0.3):
    """9:16 (portada de Short). Las portadas top del nicho (TfqzUNxWt0I 18M, jI8tmsamDqI 67K, OsQWEola0r0 52K;
    estudio 2026-12-02) son una CARA o figura grande que llena la pantalla, con texto en el centro. Aquí: rostro
    arriba ocupando ~60 % del alto, degradado negro abajo y 2 líneas ENORMES en y≈980-1400 (zona segura:
    libre arriba y<200, abajo y>1440 y la columna de botones x>900). Nunca objetos sin rostro."""
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
    W, H = 1080, 1920
    im = Image.open(fondo).convert("RGB")
    esc = max(W * zoom / im.width, H / im.height)
    im = im.resize((math.ceil(im.width * esc), math.ceil(im.height * esc)), Image.LANCZOS)
    x0 = int(min(max(im.width * fx - W / 2, 0), im.width - W))
    y0 = int(max(im.height * fy - H * 0.30, 0))  # sin tope abajo: si el rostro está bajo, el hueco queda negro bajo el degradado
    img = im.crop((x0, y0, x0 + W, y0 + H))
    img = ImageEnhance.Contrast(ImageEnhance.Brightness(img).enhance(1.15)).enhance(1.3)
    img = ImageEnhance.Color(img).enhance(1.15).filter(ImageFilter.UnsharpMask(radius=3, percent=80, threshold=2))
    sombra = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(sombra)
    for y in range(int(H * 0.45), H):
        sd.line([(0, y), (W, y)], fill=int(235 * min(1, (y - H * 0.45) / (H * 0.25))))
    img = Image.composite(Image.new("RGB", (W, H), (5, 5, 7)), img, sombra)
    lineas = [l.upper() for l in lineas]
    k = clave % len(lineas)
    ancho = 880  # x 100-980: deja libre la columna de botones al reproducirse
    fuentes = []
    for i, l in enumerate(lineas):
        s = 230 if i == k else 170
        while s > 60 and _fuente(s).getlength(l) > ancho:
            s -= 4
        fuentes.append(_fuente(s))
    alto = [f.getbbox(l)[3] - f.getbbox(l)[1] for f, l in zip(fuentes, lineas)]
    y = 1190 - (sum(alto) + 24 * (len(lineas) - 1)) / 2
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(capa)
    pos = []
    for i, (f, l, a) in enumerate(zip(fuentes, lineas, alto)):
        x = 100 + (ancho - f.getlength(l)) / 2
        yy = y - f.getbbox(l)[1]
        pos.append((x, yy, f, l, i))
        cd.text((x + 7, yy + 9), l, font=f, fill=(0, 0, 0, 230))
        y += a + 24
    img = Image.alpha_composite(img.convert("RGBA"), capa.filter(ImageFilter.GaussianBlur(9))).convert("RGB")
    d = ImageDraw.Draw(img)
    for x, yy, f, l, i in pos:
        d.text((x, yy), l, font=f, fill=(255, 226, 0) if i == k else (255, 255, 255), stroke_width=7, stroke_fill=(0, 0, 0))
    img.save(salida, "JPEG", quality=92)
    return salida


def crear_miniatura(fondo, texto, palabra, fmt, salida, marca_nombre, duelo=False):
    """Estilo editorial de canales millonarios (2M-14M vistas, verificado YouTube API):
    - CERO caja rectangular amarilla plana.
    - 16:9: banda negra editorial arriba (~22%) con tipografía gigante limpia (palabra clave en rojo/oro + resto blanco)
      y el 78% inferior 100% libre con rostros bien iluminados (duelo rojo/dorado con fusión suave sin corte recto).
    - 9:16: franja negra ahumada suave (estilo AureliusPulse 1.9M) en zona segura y>=480 con texto limpio blanco + oro/rojo."""
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
    w, h = FORMATOS[fmt]
    vertical = fmt == "9:16"

    def cargar_recorte(ruta, tw, th):
        if ruta and os.path.isfile(ruta):
            im = Image.open(ruta).convert("RGB")
            escala = max(tw / im.width, th / im.height)
            im = im.resize((math.ceil(im.width * escala), math.ceil(im.height * escala)), Image.LANCZOS)
            x0, y0 = (im.width - tw) // 2, (im.height - th) // 2
            return im.crop((x0, y0, x0 + tw, y0 + th))
        return Image.new("RGB", (tw, th), (11, 12, 16))

    def lift_gamma(im, gamma):
        lut = [min(255, int(((i / 255.0) ** gamma) * 255.0 + 0.5)) for i in range(256)]
        return im.point(lut * 3)

    def tinte_luminoso(parte, color, k, gamma=0.72, bri=1.28, con=1.28):
        p = lift_gamma(parte, gamma)
        p = ImageEnhance.Contrast(ImageEnhance.Brightness(p).enhance(bri)).enhance(con)
        g = ImageEnhance.Contrast(p.convert("L")).enhance(1.15)
        col = Image.merge("RGB", [g.point(lambda v, c=c: int(v * c / 255)) for c in color])
        return Image.blend(p, col, k)

    clave = norm_texto(palabra)

    if not vertical:
        # 16:9 — Banda negra editorial superior (22%) + escena limpia 78% inferior
        bar_h = int(h * 0.22)
        scene_h = h - bar_h
        escena = cargar_recorte(fondo, w, scene_h)
        if duelo:
            # Lado izquierdo suele ser más oscuro: levantamos gamma para que el rostro sea 100% legible en móvil
            rojo_full = tinte_luminoso(escena, (255, 62, 48), 0.72, gamma=0.58, bri=1.42, con=1.22)
            oro_full = tinte_luminoso(escena, (255, 204, 72), 0.52, gamma=0.78, bri=1.24, con=1.25)
            # Fusión horizontal suave en el centro (sin línea dura)
            grad = Image.new("L", (w, scene_h), 0)
            gd = ImageDraw.Draw(grad)
            x_ini, x_fin = int(w * 0.36), int(w * 0.64)
            for x in range(w):
                val = 0 if x <= x_ini else (255 if x >= x_fin else int(255 * (x - x_ini) / (x_fin - x_ini)))
                gd.line([(x, 0), (x, scene_h)], fill=val)
            escena = Image.composite(oro_full, rojo_full, grad)
        else:
            escena = ImageEnhance.Contrast(ImageEnhance.Brightness(lift_gamma(escena, 0.85)).enhance(1.22)).enhance(1.22)
        escena = ImageEnhance.Color(escena).enhance(1.25)

        img = Image.new("RGB", (w, h), (5, 6, 8))
        img.paste(escena, (0, bar_h))

        # Transición suave de 36px entre banda negra y escena para integración cinematográfica
        seam = Image.new("L", (w, h), 0)
        sd = ImageDraw.Draw(seam)
        sd.rectangle((0, 0, w, bar_h + 10), fill=255)
        seam = seam.filter(ImageFilter.GaussianBlur(18))
        img = Image.composite(Image.new("RGB", (w, h), (5, 6, 8)), img, seam)

        draw = ImageDraw.Draw(img)
        palabras = texto.upper().split()
        ancho_max = w - 110
        size = 178
        while size > 76:
            f = _fuente(size)
            if f.getlength(" ".join(palabras)) <= ancho_max:
                break
            size -= 4
        f = _fuente(size)
        espacio = f.getlength(" ")
        total_w = sum(f.getlength(p) for p in palabras) + espacio * max(0, len(palabras) - 1)
        x = (w - total_w) / 2
        bbox_ref = draw.textbbox((0, 0), "MACHIAVELLI", font=f)
        text_h = bbox_ref[3] - bbox_ref[1]
        y = (bar_h - text_h) / 2 - bbox_ref[1]

        for idx_p, p in enumerate(palabras):
            np = norm_texto(p)
            if duelo and idx_p == 0:
                color_txt = (255, 66, 54)      # Rojo duelo para el primer nombre
            elif duelo and idx_p == len(palabras) - 1 and len(palabras) >= 3:
                color_txt = (255, 212, 64)     # Oro duelo para el segundo nombre
            elif clave and np == clave:
                color_txt = (255, 212, 64)     # Oro vibrante para la palabra clave
            else:
                color_txt = (255, 255, 255)    # Blanco puro editorial
            draw.text((x, y), p, font=f, fill=color_txt)
            x += f.getlength(p) + espacio
    else:
        # 9:16 Shorts — Estilo AureliusPulse (1.9M) / Stoic Sage (2.4M):
        # Escena nítida + banda negra ahumada suave + texto limpio blanco/oro (CERO caja amarilla)
        img = cargar_recorte(fondo, w, h)
        img = ImageEnhance.Contrast(ImageEnhance.Brightness(lift_gamma(img, 0.88)).enhance(1.20)).enhance(1.22)
        img = ImageEnhance.Color(img).enhance(1.25)

        palabras = texto.upper().split()
        lineas = _dos_lineas(palabras, clave)
        idx_clave = next((i for i, l in enumerate(lineas) if any(norm_texto(p) == clave for p in l)), len(lineas) - 1)
        ancho_max = w - 180
        size = 152
        while size > 72:
            f = _fuente(size)
            if all(f.getlength(" ".join(l)) <= ancho_max for l in lineas):
                break
            size -= 6
        f = _fuente(size)
        paso = size * 1.15
        alto = len(lineas) * paso
        y_inicio = 510  # Zona segura y>=480 (fuera de UI superior e inferior de YouTube Shorts)

        # Banda negra ahumada suave detrás del bloque de texto (sin bordes duros)
        smoke = Image.new("L", (w, h), 0)
        sd = ImageDraw.Draw(smoke)
        sd.rectangle((0, int(y_inicio - 70), w, int(y_inicio + alto + 55)), fill=215)
        smoke = smoke.filter(ImageFilter.GaussianBlur(75))
        img = Image.composite(Image.new("RGB", (w, h), (5, 6, 8)), img, smoke)
        draw = ImageDraw.Draw(img)

        y = y_inicio
        stroke = max(7, size // 18)
        for i, l in enumerate(lineas):
            t = " ".join(l)
            x = (w - f.getlength(t)) / 2
            color_txt = (255, 212, 64) if i == idx_clave else (255, 255, 255)
            # Sombra profunda sutil + contorno negro limpio
            draw.text((x + 4, y + 6), t, font=f, fill=(0, 0, 0), stroke_width=stroke + 2, stroke_fill=(0, 0, 0))
            draw.text((x, y), t, font=f, fill=color_txt, stroke_width=stroke, stroke_fill=(0, 0, 0))
            y += paso

    img.save(salida, quality=92)
    # YouTube limita la miniatura a 2 MB
    calidad = 92
    while os.path.getsize(salida) > 2 * 1024 * 1024 and calidad > 60:
        calidad -= 8
        img.save(salida, quality=calidad)


def fondo_miniatura(carpeta, pid, datos):
    """Elige el fondo: escena marcada en miniatura.escena, o la primera escena con imagen; si no, un fotograma del segmento."""
    escenas = datos["escenas"]
    preferida = datos.get("miniatura", {}).get("escena")
    orden = ([e for e in escenas if e["id"] == preferida] if preferida else []) + escenas
    for e in orden:
        img = buscar_imagen(carpeta, e["id"])
        if img:
            return img
    for e in orden:
        seg = os.path.join(carpeta, "trabajo", pid, f"seg_{e['id']}.mp4")
        if os.path.isfile(seg):
            jpg = os.path.join(carpeta, "trabajo", pid, f"frame_{e['id']}.jpg")
            ffmpeg(carpeta, f"fotograma miniatura {pid}",
                   ["-ss", f"{duracion(seg) / 2:.2f}", "-i", seg, "-frames:v", 1, "-q:v", 2, jpg])
            return jpg
    return None


def cmd_thumbs(carpeta, pieza=None):
    m = leer_manifest(carpeta)
    guion = leer_guion(carpeta)
    colores = cargar_marca()["colors"]
    res = m["etapas"]["miniaturas"].get("piezas", {})
    # las de miniaturas_ia.py (estándar desde 2026-12-13) mandan: no pisarlas con las del estilo antiguo
    spec_ia = os.path.join(carpeta, "largo", "miniaturas_ia.json")
    hechas_ia = set()
    if os.path.exists(spec_ia):
        for v in json.load(open(spec_ia, encoding="utf-8")).get("variantes", []):
            hechas_ia.add(v.get("pieza") or ("largo" if v["id"] == "A" else None))
    for pid, fmt, datos in piezas(guion):
        if pieza not in (None, pid):
            continue
        mini = datos.get("miniatura", {})
        destino = os.path.join(carpeta, "largo" if pid == "largo" else "shorts")
        salida = os.path.join(destino, "largo_miniatura.jpg" if pid == "largo" else f"{pid}_miniatura.jpg")
        if pid in hechas_ia and os.path.exists(salida):
            res[pid] = {"archivo": os.path.relpath(salida, carpeta).replace(os.sep, "/"), "fondo": "miniaturas_ia"}
            continue
        fondo = fondo_miniatura(carpeta, pid, datos)
        if mini.get("figura"):  # id de imagen (p. ej. "S1_01"): retrato con rostro claro y luz, no un busto oscuro
            fondo = os.path.join(carpeta, "imagenes", mini["figura"] + ".png")
        if fmt == "16:9" and fondo and os.path.isfile(fondo):
            # patrón top del nicho (references/estilo.md): figura a un lado + 2-4 líneas enormes con promesa hacia "tú"
            lineas = mini.get("lineas") or [" ".join(l) for l in _dos_lineas(mini.get("texto", datos["titulo"]).split(), "")]
            crear_miniatura_lateral(fondo, lineas, salida, clave=mini.get("clave", -1), zoom=mini.get("zoom", 1.4),
                                    fx=mini.get("fx", 0.5), fy=mini.get("fy", 0.2), figura_izq=mini.get("izq", True))
        elif fmt == "9:16" and mini.get("lineas") and fondo and os.path.isfile(fondo):
            # portada de Short: rostro grande + 2-3 líneas enormes (references/estilo.md); también es el fotograma 0
            crear_portada_short(fondo, mini["lineas"], salida, clave=mini.get("clave", -1), zoom=mini.get("zoom", 1.0),
                                fx=mini.get("fx", 0.5), fy=mini.get("fy", 0.3))
        else:
            crear_miniatura(fondo, mini.get("texto", datos["titulo"]), mini.get("palabra", ""), fmt, salida, colores,
                            duelo=bool(mini.get("duelo")))
        res[pid] = {"archivo": os.path.relpath(salida, carpeta).replace(os.sep, "/"),
                    "fondo": os.path.basename(fondo) if fondo else None}
    set_etapa(m, "miniaturas", "listo", piezas=res)
    guardar_manifest(carpeta, m)
    return res


# ----------------------------------------------------------------------- copy

def capitulos(datos, tiempos):
    caps = []
    for e in datos["escenas"]:
        if e.get("capitulo") and e["id"] in tiempos:
            caps.append((tiempos[e["id"]]["inicio"], e["capitulo"]))
    # YouTube: ≥3 capítulos, el primero en 0:00, cada uno ≥10 s
    if len(caps) < 3 or caps[0][0] != 0:
        return []
    limpios = [caps[0]]
    for t, n in caps[1:]:
        if t - limpios[-1][0] >= 10:
            limpios.append((t, n))
    return limpios if len(limpios) >= 3 else []


def creditos_pieza(carpeta, pid):
    """Créditos de las obras de Wikimedia (buscar_arte.py) usadas en esta pieza: CC BY/BY-SA exigen atribución."""
    ruta = os.path.join(carpeta, "imagenes", "creditos.json")
    if not os.path.exists(ruta):
        return []
    cred = json.load(open(ruta, encoding="utf-8"))
    mias = [c for eid, c in cred.items() if (eid.startswith("L") if pid == "largo" else eid.startswith(pid + "_"))]
    return sorted({f"- {c['titulo'][5:].rsplit('.', 1)[0]}: {c['autor']} ({c['licencia']}), Wikimedia Commons" for c in mias})


def cmd_copy(carpeta):
    m = leer_manifest(carpeta)
    guion = leer_guion(carpeta)
    render = m["etapas"]["render"].get("piezas", {})
    paquete = {}
    os.makedirs(os.path.join(carpeta, "copy"), exist_ok=True)
    for pid, fmt, datos in piezas(guion):
        tiempos = render.get(pid, {}).get("escenas", {})
        caps = capitulos(datos, tiempos) if pid == "largo" else []
        hashtags = [h if h.startswith("#") else f"#{h}" for h in datos.get("hashtags", [])][:3]
        desc = datos["descripcion"].strip()
        if caps:
            etq_caps = "CHAPTERS" if cargar_marca().get("idioma") == "en" else "CAPÍTULOS"
            desc += f"\n\n{etq_caps}\n" + "\n".join(f"{fmt_tc(t)} {n}" for t, n in caps)
        cred = creditos_pieza(carpeta, pid)
        if cred:
            desc += "\n\nImágenes:\n" + "\n".join(cred)
        if hashtags:
            desc += "\n\n" + " ".join(hashtags)
        tags = datos.get("tags", [])
        # YouTube: 500 caracteres totales de tags
        recorte, total = [], 0
        for t in tags:
            if total + len(t) + 1 > 500:
                break
            recorte.append(t)
            total += len(t) + 1
        paquete[pid] = {
            "titulo": datos["titulo"],
            "titulos_alternativos": datos.get("titulo_opciones", []),
            "descripcion": desc,
            "tags": recorte,
            "hashtags": hashtags,
            "capitulos": [{"t": fmt_tc(t), "titulo": n} for t, n in caps],
            "video": render.get(pid, {}).get("archivo"),
            "miniatura": m["etapas"]["miniaturas"].get("piezas", {}).get(pid, {}).get("archivo"),
            "formato": fmt,
            "contenido_sintetico": True,
            "privacidad_inicial": "private",
        }
        md = [f"# {datos['titulo']}", ""]
        if datos.get("titulo_opciones"):
            md += ["## Títulos alternativos", ""] + [f"- {t}" for t in datos["titulo_opciones"]] + [""]
        md += ["## Descripción", "", "```", desc, "```", "", "## Tags", "", "```", ", ".join(recorte), "```", "",
               "## Hashtags", "", " ".join(hashtags), "",
               "_Contenido sintético: se declarará como alterado/sintético al subir._"]
        with open(os.path.join(carpeta, "copy", f"{pid}.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(md))
    with open(os.path.join(carpeta, "copy", "paquete.json"), "w", encoding="utf-8") as f:
        json.dump(paquete, f, ensure_ascii=False, indent=2)
    set_etapa(m, "copy", "listo")
    guardar_manifest(carpeta, m)
    return paquete


# ------------------------------------------------------------------- revisión

def escribir_revision(carpeta):
    m = leer_manifest(carpeta)
    guion = leer_guion(carpeta)
    render = m["etapas"]["render"].get("piezas", {})
    minis = m["etapas"]["miniaturas"].get("piezas", {})
    L = [f"# Revisión — {m['tema']}", "", f"Carpeta: `{m['carpeta']}` · generado {ahora()}", "",
         "Nada de esto se ha subido a YouTube. Cuando estés conforme, di **\"publicar\"** "
         "(y qué piezas); se suben en privado o programadas, nunca públicas directamente.", "",
         "| Pieza | Formato | Duración | Video | Miniatura | Título | Avisos |",
         "|---|---|---|---|---|---|---|"]
    for pid, fmt, datos in piezas(guion):
        r = render.get(pid, {})
        avisos = []
        if r.get("placeholders"):
            avisos.append(f"{len(r['placeholders'])} escenas con placeholder")
        if r.get("bucles"):
            avisos.append(f"clip repetido en bucle: {', '.join(r['bucles'])}")
        if pid != "largo" and r.get("duracion", 0) > 60:
            avisos.append("supera 60 s")
        L.append(f"| {pid} | {fmt} | {fmt_tc(r['duracion']) if r else '—'} | "
                 f"{('`' + r['archivo'] + '`') if r else 'sin render'} | "
                 f"{('`' + minis[pid]['archivo'] + '`') if pid in minis else '—'} | {datos['titulo']} | "
                 f"{'; '.join(avisos) or 'ok'} |")
    L += ["", "## Qué revisar", "",
          "- [ ] Voz y ritmo (pausas, pronunciación)",
          "- [ ] Subtítulos palabra a palabra sincronizados",
          "- [ ] Escenas sin repetirse entre Shorts",
          "- [ ] Miniaturas legibles en tamaño pequeño",
          "- [ ] Títulos, descripción, tags y capítulos en `copy/`", "",
          "Para rehacer una pieza: `python director.py render <carpeta> --pieza S3` "
          "(o solo la miniatura: `thumbs --pieza S3`)."]
    with open(os.path.join(carpeta, "REVISION.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    set_etapa(m, "revision", "lista_para_revisar")
    evento(m, "Carpeta lista para revisión")
    guardar_manifest(carpeta, m)


# ------------------------------------------------------------- PAUSA 0: temas
#
# Claude investiga (cadena de fuentes: canales/PLAYBOOK.md §2b; NexLev -> vidIQ -> ...) y escribe
# output/_temas/<fecha>/temas.json. Este módulo valida, puntúa, marca temas ya
# producidos y escribe TEMAS.md para que el usuario elija.

TEMAS_DIR = os.path.join(OUTPUT_DIR, "_temas")
# Pesos (suman 100). Curiosidad y demanda probada pesan más: es lo que mueve el CTR.
PESOS_TEMA = {"curiosidad": 25, "demanda": 25, "emocion": 15, "brecha": 15, "shorts": 10, "marca": 10}
CRITERIOS_TEMA = {
    "curiosidad": "brecha de información / bucle abierto ('lo que nadie te dice de…')",
    "demanda": "evidencia real: outliers del nicho y volumen de búsqueda",
    "emocion": "toca miedo, ego, envidia, traición o poder personal",
    "brecha": "poca competencia buena en español para ese ángulo (5 = hueco claro)",
    "shorts": "da para 7 Shorts distintos, cada uno con su propio gancho",
    "marca": "encaja con estoicismo / psicología defensiva / límites y el busto romano",
}


def carpeta_temas(fecha=None):
    return os.path.join(TEMAS_DIR, fecha or dt.date.today().isoformat())


def temas_producidos():
    hechos = {}
    if os.path.isdir(OUTPUT_DIR):
        for n in os.listdir(OUTPUT_DIR):
            mp = os.path.join(OUTPUT_DIR, n, "manifest.json")
            if os.path.isfile(mp):
                try:
                    with open(mp, encoding="utf-8") as f:
                        hechos[slugify(json.load(f).get("tema", ""))] = n
                except (OSError, ValueError):
                    pass
    return hechos


def puntuar_tema(t):
    p = t.get("puntuacion") or {}
    for k in PESOS_TEMA:
        v = p.get(k)
        if not isinstance(v, (int, float)) or not 1 <= v <= 5:
            raise DirectorError(f"Tema '{t.get('tema')}': puntuacion.{k} debe ser un número de 1 a 5.")
    return round(sum(PESOS_TEMA[k] * (p[k] - 1) / 4 for k in PESOS_TEMA), 1)


def cmd_temas(fecha=None):
    d = carpeta_temas(fecha)
    ruta = os.path.join(d, "temas.json")
    if not os.path.isfile(ruta):
        os.makedirs(d, exist_ok=True)
        raise DirectorError(f"Falta {ruta}. Claude debe investigar y escribirlo primero (ver SKILL.md, PAUSA 0).")
    with open(ruta, encoding="utf-8") as f:
        datos = json.load(f)
    temas = datos.get("temas") or []
    if not temas:
        raise DirectorError("temas.json no tiene la lista 'temas'.")
    hechos = temas_producidos()
    for t in temas:
        for k in ("tema", "angulo", "titulo_gancho", "miniatura_texto"):
            if not t.get(k):
                raise DirectorError(f"Un tema no tiene '{k}': {t.get('tema', t)}")
        t["score"] = puntuar_tema(t)
        t["ya_producido"] = hechos.get(slugify(t["tema"]))
    temas.sort(key=lambda t: (t["ya_producido"] is not None, -t["score"]))
    for i, t in enumerate(temas, 1):
        t["n"] = i
    datos["temas"] = temas
    datos["puntuado"] = ahora()
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)

    L = [f"# PAUSA 0: temas candidatos ({os.path.basename(d)})", ""]
    if datos.get("resumen"):
        L += [datos["resumen"], ""]
    L += ["Puntuación /100 = " + " + ".join(f"{k} {w}" for k, w in PESOS_TEMA.items()) + " (cada criterio de 1 a 5).", "",
          "| # | Score | Tema | Título gancho | Miniatura |", "|---|---|---|---|---|"]
    for t in temas:
        marca_hecho = f" ⚠ ya producido ({t['ya_producido']})" if t["ya_producido"] else ""
        L.append(f"| {t['n']} | **{t['score']}** | {t['tema']}{marca_hecho} | {t['titulo_gancho']} | {t['miniatura_texto']} |")
    L.append("")
    for t in temas:
        p = t["puntuacion"]
        L += [f"## {t['n']}. {t['tema']}: {t['score']}/100", "",
              f"- **Ángulo:** {t['angulo']}",
              f"- **Título gancho:** {t['titulo_gancho']}",
              f"- **Miniatura:** {t['miniatura_texto']}",
              "- **Puntuación:** " + ", ".join(f"{k} {p[k]}" for k in PESOS_TEMA)]
        if t.get("por_que"):
            L.append(f"- **Por qué funciona:** {t['por_que']}")
        if t.get("shorts"):
            L.append("- **Shorts posibles:** " + " · ".join(t["shorts"]))
        for e in t.get("evidencia") or []:
            L.append(f"  - Evidencia: «{e.get('titulo')}» ({e.get('canal', '?')}): {e.get('vistas', '?')} vistas"
                     + (f", x{e['multiplicador']} sobre su media" if e.get("multiplicador") else "")
                     + (f" ({e['url']})" if e.get("url") else ""))
        for kw in t.get("keywords") or []:
            L.append(f"  - Keyword: {kw.get('kw')} (volumen {kw.get('volumen', '?')}, competencia {kw.get('competencia', '?')})")
        if t.get("riesgos"):
            L.append(f"- **Riesgos:** {t['riesgos']}")
        L.append("")
    L += ["---", "Elige con: `python director.py elegir <n>` (o dime el número)."]
    with open(os.path.join(d, "TEMAS.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    return d, temas


def cmd_elegir(n, fecha=None):
    d = carpeta_temas(fecha)
    ruta = os.path.join(d, "temas.json")
    if not os.path.isfile(ruta):
        raise DirectorError(f"Falta {ruta}. Ejecuta primero 'temas'.")
    with open(ruta, encoding="utf-8") as f:
        temas = json.load(f).get("temas") or []
    t = next((x for x in temas if x.get("n") == n), None)
    if not t:
        raise DirectorError(f"No hay tema número {n} en {ruta}. Ejecuta 'temas' para numerarlos.")
    carpeta = cmd_new(t["tema"])
    with open(os.path.join(carpeta, "guion", "tema.json"), "w", encoding="utf-8") as f:
        json.dump(t, f, ensure_ascii=False, indent=2)
    m = leer_manifest(carpeta)
    m["pausa0"] = {"origen": os.path.relpath(ruta, BASE_DIR), "n": n, "score": t.get("score")}
    evento(m, f"Tema elegido en PAUSA 0: #{n} ({t.get('score')}/100)")
    guardar_manifest(carpeta, m)
    return carpeta, t


# ------------------------------------------------------------------------ CLI

def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Director de producción — La Mente Observadora")
    ap.add_argument("--marca", help="id de brands_db.json (p. ej. watchful_stoic_mind); por defecto la_mente_observadora")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new"); p.add_argument("tema"); p.add_argument("--fecha")
    for nombre in ("validate", "prompts", "status", "copy", "package"):
        sub.add_parser(nombre).add_argument("carpeta")
    p = sub.add_parser("approve"); p.add_argument("carpeta"); p.add_argument("etapa", choices=["guiones", "imagenes"])
    p = sub.add_parser("render"); p.add_argument("carpeta"); p.add_argument("--pieza")
    p.add_argument("--placeholders", action="store_true", help="prueba: rellena escenas sin material con el loop de assets")
    p.add_argument("--engine", default="auto", choices=["auto", "remotion", "ffmpeg"], help="motor de render (auto usa Remotion si existe scene_plan.json)")
    p = sub.add_parser("thumbs"); p.add_argument("carpeta"); p.add_argument("--pieza")
    p = sub.add_parser("temas", help="PAUSA 0: puntúa output/_temas/<fecha>/temas.json y escribe TEMAS.md")
    p.add_argument("--fecha")
    p = sub.add_parser("elegir", help="crea la producción con el tema n de la PAUSA 0")
    p.add_argument("n", type=int); p.add_argument("--fecha")
    a = ap.parse_args(argv)
    if a.marca:
        global BRAND_ID
        BRAND_ID = a.marca

    try:
        if a.cmd == "temas":
            d, temas = cmd_temas(a.fecha)
            for t in temas:
                print(f"  {t['n']:>2}. {t['score']:>5}  {t['tema']}" + ("  (ya producido)" if t["ya_producido"] else ""))
            print(f"PAUSA 0: revisa {os.path.join(d, 'TEMAS.md')} y elige con 'elegir <n>'.")
            return 0
        if a.cmd == "elegir":
            c, t = cmd_elegir(a.n, a.fecha)
            print(f"Producción creada: {c}\nTema: {t['tema']} ({t.get('score')}/100)\n"
                  "Siguiente: Claude escribe guion/guion.json usando guion/tema.json y ejecuta 'validate'.")
            return 0
        if a.cmd == "new":
            c = cmd_new(a.tema, a.fecha)
            print(f"Producción creada: {c}\nSiguiente: escribe guion/guion.json y ejecuta 'validate'.")
            return 0
        c = resolver_carpeta(a.carpeta)
        if a.cmd == "validate":
            resumen, avisos = cmd_validate(c)
            for pid, r in resumen.items():
                print(f"  {pid:<6} {r['palabras']:>5} palabras  ~{fmt_tc(r['seg_estimados'])}  {r['escenas']} escenas  — {r['titulo']}")
            for av in avisos:
                print(f"  AVISO: {av}")
            print("PAUSA 1: revisa guion/GUION.md y aprueba con 'approve <carpeta> guiones'.")
        elif a.cmd == "approve":
            cmd_approve(c, a.etapa)
            print(f"Aprobado: {a.etapa}")
        elif a.cmd == "prompts":
            n, k, ni = cmd_prompts(c)
            print(f"Hoja de Flow lista: flow/HOJA_FLOW.md ({n} escenas, {ni} imágenes, {k} clips animados).")
        elif a.cmd == "status":
            print(cmd_status(c))
        elif a.cmd == "render":
            r = cmd_render(c, a.pieza, a.placeholders, engine_mode=a.engine)
            for pid, info in r.items():
                print(f"  {pid:<6} {info['archivo']}  {fmt_tc(info['duracion'])}"
                      + (f"  ({len(info['placeholders'])} placeholders)" if info["placeholders"] else ""))
            print(f"Listo para revisar: {os.path.join(c, 'REVISION.md')}")
        elif a.cmd == "package":
            out_md = cmd_package(c)
            print(f"PAUSA ÚNICA lista: {out_md}")
        elif a.cmd == "thumbs":
            for pid, info in cmd_thumbs(c, a.pieza).items():
                print(f"  {pid:<6} {info['archivo']}")
        elif a.cmd == "copy":
            cmd_copy(c)
            print("Copy regenerado en copy/.")
        return 0
    except DirectorError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
