"""
Script DNA & Hybrid Storyboard Planner (VidStudio v2)
=====================================================

1. `analyze-outliers <carpeta_temas>`: extrae WPM, palabras en 0-30s y reglas
   de gancho desde `outliers_transcripts.json` -> escribe `script_rules.md`.
2. `plan <carpeta_produccion> [--hero-budget 8]`: toma `guion/guion.json` y
   construye `guion/scene_plan.json` + `flow/HOJA_HERO_V2.md`, asignando solo
   6-10 imágenes hero y rotando 10 arquetipos Remotion anti-plantilla.

Uso:
  python script_dna.py analyze-outliers output/_temas/2026-11-23
  python script_dna.py plan 2026-11-17_machiavelli-vs-the-stoics --hero-budget 8
"""

import argparse
import json
import os
import re
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

ROTATION_ARCHETYPES = [
    "tactic_diagram_svg",
    "machiavelli_stoic_duel",
    "kinetic_quote",
    "weak_vs_stoic_matrix",
    "psychological_scale",
    "historical_archive",
    "data_insight",
]


def resolve_prod_dir(arg):
    for c in (arg, os.path.join(OUTPUT_DIR, arg), os.path.join(BASE_DIR, arg)):
        if os.path.isfile(os.path.join(c, "manifest.json")):
            return os.path.abspath(c)
    raise FileNotFoundError(f"No encuentro manifest.json en '{arg}'")


def analyze_outliers(temas_dir):
    tr_path = os.path.join(temas_dir, "outliers_transcripts.json")
    if not os.path.isfile(tr_path):
        raise FileNotFoundError(f"Falta {tr_path}. Ejecuta primero radar_v2.py.")
    items = json.load(open(tr_path, encoding="utf-8"))
    lines = ["# Script Rules (ADN Empírico de Outliers)", ""]
    wpms, hooks = [], []
    for it in items:
        segs = it.get("segments", [])
        full = " ".join(s["text"] for s in segs)
        words = full.split()
        dur_min = max(0.5, it.get("duration_s", 600) / 60.0)
        wpm = round(len(words) / dur_min, 1)
        h30 = " ".join(s["text"] for s in segs if s["start"] <= 30.0)
        wpms.append(wpm)
        hooks.append(len(h30.split()))
        lines += [
            f"## {it['title']} ({it['channel']} — {it['views']:,} views, x{it['multiplier']})",
            f"- **WPM:** `{wpm}` | **Palabras totales:** `{len(words)}` | **Palabras 0–30 s:** `{len(h30.split())}`",
            f"- **Gancho 0–30 s:** > {h30[:360]}...",
            "",
        ]
    avg_wpm = round(sum(wpms) / len(wpms), 1) if wpms else 150.0
    avg_h30 = int(round(sum(hooks) / len(hooks))) if hooks else 75
    lines += [
        "---",
        "## Reglas obligatorias extraídas para el guion",
        f"- **Ritmo objetivo:** `{avg_wpm}` WPM (rango saludable `140–160` WPM).",
        f"- **Gancho 0–30 s:** `{avg_h30}` palabras aprox. Cero saludos; abrir con espejo directo en 2.ª persona o micro-paradoja.",
        "- **Variedad visual:** rotar los 10 arquetipos Remotion; nunca 2 escenas consecutivas con el mismo layout.",
    ]
    out_md = os.path.join(temas_dir, "script_rules.md")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"OK Script DNA -> {out_md} (avg WPM={avg_wpm}, hook30={avg_h30} words)")
    return out_md


def _pick_headline(scene):
    if scene.get("capitulo"):
        return scene["capitulo"].upper()
    nar = (scene.get("narracion") or "").strip()
    first_sent = re.split(r"[.!?]", nar)[0].strip()
    words = first_sent.split()[:7]
    return " ".join(words).upper() or scene["id"]


def _extract_highlight_words(text):
    words = re.findall(r"[A-Za-zÁÉÍÓÚÑáéíóúñ]{5,}", text or "")
    seen = []
    for w in words:
        u = w.upper()
        if u not in seen:
            seen.append(u)
        if len(seen) >= 4:
            break
    return seen


def plan_production(carpeta_arg, hero_budget=8):
    carpeta = resolve_prod_dir(carpeta_arg)
    manifest = json.load(open(os.path.join(carpeta, "manifest.json"), encoding="utf-8"))
    guion = json.load(open(os.path.join(carpeta, "guion", "guion.json"), encoding="utf-8"))
    marca = manifest.get("marca", "la_mente_observadora")
    idioma = "en" if marca == "watchful_stoic_mind" else "es"

    plan = {
        "version": 2,
        "marca": marca,
        "idioma": idioma,
        "hero_budget": hero_budget,
        "hero_scenes": [],
        "piezas": {},
    }

    hero_prompts = []

    # 1. Planificar LARGO (16:9)
    largo_escenas = guion["largo"]["escenas"]
    n_largo = len(largo_escenas)
    # Seleccionar exactamente <= hero_budget índices distribuidos (siempre 0 y último + capítulos clave)
    hero_indices = {0, n_largo - 1}
    cap_indices = [i for i, e in enumerate(largo_escenas) if i > 0 and e.get("capitulo")]
    step = max(1, len(cap_indices) // max(1, hero_budget - 2)) if cap_indices else max(1, n_largo // max(1, hero_budget))
    for idx in cap_indices[::step]:
        if len(hero_indices) < hero_budget:
            hero_indices.add(idx)
    while len(hero_indices) < min(hero_budget, n_largo):
        cand = int(len(hero_indices) * n_largo / hero_budget)
        hero_indices.add(min(n_largo - 1, cand))

    planned_largo = []
    rot_cursor = 0
    prev_arch = None
    law_counter = 0

    for i, e in enumerate(largo_escenas):
        is_hero = i in hero_indices
        if i == n_largo - 1:
            arch = "stoic_command_cta"
        elif is_hero:
            arch = "hero_parallax"
        elif e.get("capitulo") and i > 0:
            law_counter += 1
            arch = "law_chapter_card"
        else:
            arch = ROTATION_ARCHETYPES[rot_cursor % len(ROTATION_ARCHETYPES)]
            if arch == prev_arch:
                rot_cursor += 1
                arch = ROTATION_ARCHETYPES[rot_cursor % len(ROTATION_ARCHETYPES)]
            rot_cursor += 1

        prev_arch = arch
        img_rel = f"imagenes/{e['id']}.png"
        if is_hero:
            plan["hero_scenes"].append(e["id"])
            hero_prompts.append((e["id"], "16:9", e.get("visual", "")))

        planned_largo.append({
            "id": e["id"],
            "fase": e.get("fase", "ley"),
            "capitulo": e.get("capitulo"),
            "law_number": f"LAW #{law_counter}" if arch == "law_chapter_card" else None,
            "archetype": arch,
            "is_hero_image": is_hero,
            "hero_image_path": img_rel if is_hero else None,
            "headline": _pick_headline(e),
            "subheadline": (e.get("narracion") or "")[:95],
            "highlight_words": _extract_highlight_words(e.get("narracion")),
        })

    plan["piezas"]["largo"] = {"formato": "16:9", "escenas": planned_largo}

    # 2. Planificar SHORTS (9:16) — solo 1 imagen hero por Short (S*_01) + 4 escenas Remotion
    short_cycle = ["tactic_diagram_svg", "machiavelli_stoic_duel", "weak_vs_stoic_matrix", "stoic_command_cta"]
    for s in guion.get("shorts", []):
        sid = s["id"]
        escenas_s = []
        for idx, e in enumerate(s["escenas"]):
            is_hero = idx == 0
            arch = "hero_parallax" if is_hero else short_cycle[(idx - 1) % len(short_cycle)]
            img_rel = f"imagenes/{e['id']}.png"
            if is_hero:
                plan["hero_scenes"].append(e["id"])
                hero_prompts.append((e["id"], "9:16", e.get("visual", "")))
            escenas_s.append({
                "id": e["id"],
                "fase": e.get("fase", "diagnostico"),
                "capitulo": s.get("miniatura", {}).get("texto") if idx == 0 else None,
                "archetype": arch,
                "is_hero_image": is_hero,
                "hero_image_path": img_rel if is_hero else None,
                "headline": _pick_headline(e),
                "subheadline": (e.get("narracion") or "")[:85],
                "highlight_words": _extract_highlight_words(e.get("narracion")),
            })
        plan["piezas"][sid] = {"formato": "9:16", "escenas": escenas_s}

    out_json = os.path.join(carpeta, "guion", "scene_plan.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=False)

    os.makedirs(os.path.join(carpeta, "flow"), exist_ok=True)
    hoja = [
        f"# Hoja de Imágenes Hero v2 ({len(hero_prompts)} imágenes totales en vez de ~434)",
        "",
        "Solo estas escenas requieren imagen generada; el resto se anima 100% en Remotion.",
        "",
    ]
    for eid, fmt, vis in hero_prompts:
        hoja.append(f"- **`{eid}` ({fmt})** -> `imagenes/{eid}.png`: {vis}")
    hoja_path = os.path.join(carpeta, "flow", "HOJA_HERO_V2.md")
    with open(hoja_path, "w", encoding="utf-8") as f:
        f.write("\n".join(hoja))

    print(
        f"OK Scene Plan -> {out_json} | largo={n_largo} escenas ({len(hero_indices)} hero) "
        f"| shorts={len(guion.get('shorts', []))} | TOTAL hero images={len(hero_prompts)}"
    )
    return out_json


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="VidStudio v2 Script DNA & Hybrid Planner")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("analyze-outliers")
    p1.add_argument("temas_dir")
    p2 = sub.add_parser("plan")
    p2.add_argument("carpeta")
    p2.add_argument("--hero-budget", type=int, default=8)
    a = ap.parse_args()
    if a.cmd == "analyze-outliers":
        analyze_outliers(a.temas_dir)
    elif a.cmd == "plan":
        plan_production(a.carpeta, a.hero_budget)
    return 0


if __name__ == "__main__":
    sys.exit(main())
