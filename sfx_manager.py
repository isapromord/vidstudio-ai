"""
SFX Manager — VidStudio v2
==========================

Construye y verifica la biblioteca local de efectos de sonido que el motor
Remotion (vía whisper_remotion_bridge.py) dispara en cada cambio de escena,
tarjeta de capítulo, nodo de diagrama, cita o palabra clave.

- Reutiliza assets/sfx_boom.mp3 y assets/sfx_whoosh.mp3 (ya existentes).
- Descarga los WAV oficiales de Remotion (remotion.media) si hay red.
- Sintetiza con FFmpeg (determinista, sin copyright) los efectos cinemáticos
  oscuros que faltan. Si una descarga falla, la categoría usa el sintético.

Uso:
  python sfx_manager.py --build      # crea assets/sfx/ y assets/sfx_catalog.json
  python sfx_manager.py --verify     # comprueba que todos los archivos existen y duran > 0
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
SFX_DIR = os.path.join(ASSETS_DIR, "sfx")
CATALOG = os.path.join(ASSETS_DIR, "sfx_catalog.json")

SR = 48000

# Síntesis determinista (aevalsrc / anoisesrc). Todas en estéreo 48 kHz.
SINTETICOS = {
    "boom_deep.wav": (
        "aevalsrc='0.95*sin(2*PI*(62*t-14*t*t))*exp(-3.2*t)+0.25*sin(2*PI*31*t)*exp(-2.2*t)':s=48000:d=1.8",
        "lowpass=f=900,afade=t=out:st=1.4:d=0.4",
    ),
    "sub_drop_deep.wav": (
        "aevalsrc='0.9*sin(2*PI*(90*t-30*t*t))*exp(-2.4*t)':s=48000:d=1.4",
        "lowpass=f=600,afade=t=out:st=1.0:d=0.4",
    ),
    "whoosh_low.wav": (
        "anoisesrc=d=0.95:c=pink:a=0.7:r=48000:seed=7",
        "highpass=f=140,lowpass=f=2400,afade=t=in:d=0.38,afade=t=out:st=0.42:d=0.53",
    ),
    "metallic_hit.wav": (
        "aevalsrc='(0.45*sin(2*PI*196*t)+0.32*sin(2*PI*523*t)+0.22*sin(2*PI*1187*t)+0.16*sin(2*PI*1873*t))*exp(-3.0*t)':s=48000:d=2.2",
        "afade=t=out:st=1.7:d=0.5",
    ),
    "tick_stoic.wav": (
        "aevalsrc='0.7*sin(2*PI*1500*t)*exp(-55*t)+0.3*sin(2*PI*3000*t)*exp(-80*t)':s=48000:d=0.18",
        "afade=t=out:st=0.12:d=0.06",
    ),
    "riser_tension_2s.wav": (
        "aevalsrc='0.38*sin(2*PI*(110*t+70*t*t))*(t/2.0)+0.12*sin(2*PI*(220*t+140*t*t))*(t/2.0)':s=48000:d=2.0",
        "afade=t=in:d=0.6,afade=t=out:st=1.85:d=0.15",
    ),
    "ding_gold.wav": (
        "aevalsrc='(0.5*sin(2*PI*1318.5*t)+0.28*sin(2*PI*2637*t)+0.12*sin(2*PI*3955*t))*exp(-4.2*t)':s=48000:d=1.4",
        "afade=t=out:st=1.1:d=0.3",
    ),
    "page_turn_soft.wav": (
        "anoisesrc=d=0.45:c=white:a=0.45:r=48000:seed=11",
        "bandpass=f=3200:width_type=o:w=1.4,afade=t=in:d=0.06,afade=t=out:st=0.12:d=0.33",
    ),
    "low_drone_pulse.wav": (
        "aevalsrc='0.32*sin(2*PI*55*t)*(0.65+0.35*sin(2*PI*0.5*t))+0.1*sin(2*PI*110*t)':s=48000:d=6.0",
        "afade=t=in:d=1.0,afade=t=out:st=5.0:d=1.0",
    ),
}

# WAV oficiales de Remotion (documentados en el skill remotion-markup/sfx.md)
DESCARGAS = {
    "rm_whoosh.wav": "https://remotion.media/whoosh.wav",
    "rm_whip.wav": "https://remotion.media/whip.wav",
    "rm_page_turn.wav": "https://remotion.media/page-turn.wav",
    "rm_switch.wav": "https://remotion.media/switch.wav",
    "rm_ding.wav": "https://remotion.media/ding.wav",
    "rm_shutter.wav": "https://remotion.media/shutter-modern.wav",
}

# Categoría -> (archivo preferido, alternativa sintética, volumen relativo)
CATEGORIAS = {
    "hook_impact": ("boom_deep.wav", "boom_deep.wav", 0.55),
    "scene_transition": ("rm_whoosh.wav", "whoosh_low.wav", 0.32),
    "chapter_card": ("metallic_hit.wav", "metallic_hit.wav", 0.42),
    "diagram_node": ("tick_stoic.wav", "tick_stoic.wav", 0.30),
    "quote_reveal": ("rm_page_turn.wav", "page_turn_soft.wav", 0.34),
    "tension_riser": ("riser_tension_2s.wav", "riser_tension_2s.wav", 0.26),
    "key_stat": ("ding_gold.wav", "ding_gold.wav", 0.24),
    "duel_clash": ("sub_drop_deep.wav", "sub_drop_deep.wav", 0.50),
    "cta_close": ("rm_whip.wav", "whoosh_low.wav", 0.30),
    "ambient_drone": ("low_drone_pulse.wav", "low_drone_pulse.wav", 0.18),
}


def _ffmpeg(args):
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + args
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg falló ({r.returncode}): {r.stderr.strip()[-600:]}")


def duracion(ruta):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", ruta],
        capture_output=True, text=True,
    )
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def sintetizar(nombre, fuente, filtros):
    destino = os.path.join(SFX_DIR, nombre)
    _ffmpeg(["-f", "lavfi", "-i", fuente, "-af", f"{filtros},aformat=sample_fmts=s16:channel_layouts=stereo",
             "-ar", str(SR), destino])
    return destino


def descargar(nombre, url):
    destino = os.path.join(SFX_DIR, nombre)
    tmp = destino + ".download"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        # Normaliza a estéreo 48 kHz s16 para que la mezcla FFmpeg sea homogénea
        _ffmpeg(["-i", tmp, "-ar", str(SR), "-ac", "2", "-sample_fmt", "s16", destino])
        return destino
    except Exception as e:  # red o formato: se usará el sintético
        print(f"  [aviso] no se pudo descargar {url}: {type(e).__name__}: {e}")
        return None
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def build():
    os.makedirs(SFX_DIR, exist_ok=True)
    print("→ Sintetizando SFX cinemáticos...")
    for nombre, (fuente, filtros) in SINTETICOS.items():
        sintetizar(nombre, fuente, filtros)
        print(f"  ok  {nombre} ({duracion(os.path.join(SFX_DIR, nombre)):.2f}s)")

    print("→ Reutilizando assets existentes...")
    for src, dst in (("sfx_boom.mp3", "legacy_boom.wav"), ("sfx_whoosh.mp3", "legacy_whoosh.wav")):
        p = os.path.join(ASSETS_DIR, src)
        if os.path.isfile(p):
            _ffmpeg(["-i", p, "-ar", str(SR), "-ac", "2", "-sample_fmt", "s16", os.path.join(SFX_DIR, dst)])
            print(f"  ok  {dst}")

    print("→ Descargando WAV oficiales de Remotion...")
    for nombre, url in DESCARGAS.items():
        if descargar(nombre, url):
            print(f"  ok  {nombre}")

    catalogo = {"version": 1, "sample_rate": SR, "categories": {}}
    for cat, (pref, alt, vol) in CATEGORIAS.items():
        elegido = pref if os.path.isfile(os.path.join(SFX_DIR, pref)) else alt
        catalogo["categories"][cat] = {
            "file": f"sfx/{elegido}",
            "volume": vol,
            "duration": round(duracion(os.path.join(SFX_DIR, elegido)), 3),
        }
    with open(CATALOG, "w", encoding="utf-8") as f:
        json.dump(catalogo, f, indent=2, ensure_ascii=False)
    print(f"→ Catálogo escrito: {CATALOG} ({len(catalogo['categories'])} categorías)")
    return catalogo


def cargar_catalogo():
    if not os.path.isfile(CATALOG):
        raise FileNotFoundError(f"Falta {CATALOG}. Ejecuta: python sfx_manager.py --build")
    with open(CATALOG, encoding="utf-8") as f:
        return json.load(f)


def verify():
    cat = cargar_catalogo()
    fallos = []
    for nombre, info in cat["categories"].items():
        ruta = os.path.join(ASSETS_DIR, info["file"])
        d = duracion(ruta) if os.path.isfile(ruta) else 0.0
        estado = "ok" if d > 0 else "FALTA"
        if d <= 0:
            fallos.append(nombre)
        print(f"  {estado:<5} {nombre:<17} {info['file']:<28} {d:.2f}s vol={info['volume']}")
    if fallos:
        print(f"ERROR: categorías sin archivo válido: {', '.join(fallos)}")
        return 1
    print(f"OK: {len(cat['categories'])} categorías verificadas.")
    return 0


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Biblioteca SFX de VidStudio v2")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    if a.build:
        build()
    if a.verify or not a.build:
        return verify()
    return 0


if __name__ == "__main__":
    sys.exit(main())
