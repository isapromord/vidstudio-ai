"""
Whisper + Edge-TTS + 2-Pass Loudnorm -> Remotion Bridge (VidStudio v2)
======================================================================

Conecta el pipeline de voz y transcripción de VidStudio con `remotion-engine/`:
1. Sintetiza cada escena con edge-tts (usando la voz de la marca) y recorta silencios muertos.
2. Transcribe la voz con faster-whisper (`word_timestamps=True`) y alinea con el guion real.
3. Mezcla voz + música oscura (`bg_dark.mp3`) + SFX del catálogo (`sfx_catalog.json`)
   usando **doble pasada `loudnorm` (`I=-14:TP=-1.5:LRA=7`)** para lograr -14.0 LUFS reales.
4. Copia audio e imágenes hero a `remotion-engine/public/active_render/` y escribe
   `remotion_props.json` listo para `npx remotion render`.

Uso:
  python whisper_remotion_bridge.py --pilot    # construye el piloto real de 30s para @WatchfulStoicMind
"""

import argparse
import asyncio
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
import wave
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
REMOTION_DIR = os.path.join(BASE_DIR, "remotion-engine")
ACTIVE_PUBLIC = os.path.join(REMOTION_DIR, "public", "active_render")
BRANDS_DB = os.path.join(BASE_DIR, "brands_db.json")
FPS = 30

CRIMSON_WORDS = {
    "TRAP", "FEAR", "MANIPULATE", "MANIPULATOR", "MANIPULATORS", "REACT", "REACTION",
    "DEBT", "CONTROL", "DANGER", "DANGEROUS", "LIE", "LIES", "WEAK", "WEAKNESS",
    "ENEMY", "ENEMIES", "PROVOKE", "PROVOCATION", "RAGE", "ANGER", "BETRAYAL",
    "TRAMPA", "MIEDO", "MANIPULA", "MANIPULADOR", "REACCION", "DEUDA", "PELIGRO",
    "MENTIRA", "DEBIL", "ENEMIGO", "ENEMIGOS", "IRA", "RABIA", "TRAICION",
}

GOLD_WORDS = {
    "POWER", "SILENCE", "STOIC", "STOICS", "CALM", "CONTROL", "RULE", "LAW",
    "FRAME", "PAUSE", "MIND", "OBSERVER", "WATCHFUL", "SOVEREIGNTY", "RESPECT",
    "DISCIPLINE", "MASTERY", "LEVERAGE", "STRATEGY", "STRATEGIC", "TRUTH", "ENDS",
    "PODER", "SILENCIO", "ESTOICO", "ESTOICOS", "CALMA", "REGLA", "LEY",
    "PAUSA", "MENTE", "OBSERVADOR", "OBSERVADORA", "RESPETO", "DISCIPLINA", "ESTRATEGIA",
}

ARCHETYPE_SFX = {
    "hero_parallax": "hook_impact",
    "machiavelli_stoic_duel": "duel_clash",
    "tactic_diagram_svg": "diagram_node",
    "kinetic_quote": "quote_reveal",
    "weak_vs_stoic_matrix": "scene_transition",
    "law_chapter_card": "chapter_card",
    "psychological_scale": "tension_riser",
    "historical_archive": "quote_reveal",
    "data_insight": "key_stat",
    "stoic_command_cta": "cta_close",
}


def _run_ffmpeg(args):
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + [str(a) for a in args]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg error ({res.returncode}): {res.stderr.strip()[-1000:]}")


def ffprobe_duration(path):
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path],
        capture_output=True, text=True,
    )
    return float(res.stdout.strip())


def measure_lufs(path):
    cmd = [
        "ffmpeg", "-hide_banner", "-i", path,
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json",
        "-f", "null", "-",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", res.stderr, flags=re.DOTALL)
    if not m:
        raise RuntimeError(f"No se pudo medir loudnorm en {path}:\n{res.stderr[-800:]}")
    return json.loads(m.group(0))


def _norm(w):
    w = unicodedata.normalize("NFD", (w or "").lower())
    return re.sub(r"[^a-z0-9ñ]", "", "".join(c for c in w if unicodedata.category(c) != "Mn"))


def align_words_with_script(whisper_words, script_text):
    """El texto sale SIEMPRE del guion (la voz TTS lo lee literal); faster-whisper solo aporta los tiempos.
    Whisper "base" se salta frases enteras y oye palabras que no existen (2026-12-07)."""
    script_tokens = [t for t in script_text.split() if _norm(t)]
    if not whisper_words:
        return []
    gn = [_norm(w) for w in script_tokens]
    wn = [_norm(w["word"]) for w in whisper_words]
    aligned = []

    def repartir(toks, t0, t1, prob):
        total = sum(len(t) for t in toks) or 1
        t = t0
        for tok in toks:
            d = (t1 - t0) * len(tok) / total
            aligned.append({"word": tok, "start": t, "end": t + d, "prob": prob})
            t += d

    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, wn, gn, autojunk=False).get_opcodes():
        orig, toks = whisper_words[i1:i2], script_tokens[j1:j2]
        if op == "delete":  # palabra inventada por Whisper
            continue
        if op == "equal" or len(orig) == len(toks):
            aligned += [{**w, "word": tok} for w, tok in zip(orig, toks)]
            continue
        # tramo que Whisper omitió, partió o juntó: ocupa el hueco entre las palabras vecinas
        t0 = aligned[-1]["end"] if aligned else 0.0
        t1 = whisper_words[i2]["start"] if i2 < len(whisper_words) else max(whisper_words[-1]["end"], t0 + 0.25 * len(toks))
        if orig and orig[-1]["end"] - orig[0]["start"] >= 0.12 * len(toks):
            t0, t1 = orig[0]["start"], orig[-1]["end"]
        elif t1 - t0 < 0.12 * len(toks) and aligned:  # sin hueco: comparte el tiempo de la palabra anterior
            prev = aligned.pop()
            t0, toks = prev["start"], [prev["word"]] + toks
        repartir(toks, t0, max(t1, t0 + 0.05), 0.5)
    return aligned


def extract_word_captions(wav_path, escenas, timings, language="en"):
    """Transcribe y alinea escena por escena: un fallo de Whisper no se arrastra a la siguiente."""
    from faster_whisper import WhisperModel

    tmp16 = wav_path + ".16k.wav"
    _run_ffmpeg(["-i", wav_path, "-ar", "16000", "-ac", "1", "-acodec", "pcm_s16le", tmp16])
    try:
        with wave.open(tmp16, "rb") as wf:
            raw = wf.readframes(wf.getnframes())
            audio_np = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    finally:
        if os.path.exists(tmp16):
            os.remove(tmp16)

    model = WhisperModel("base", device="cpu", compute_type="int8")
    aligned = []
    for e, tm in zip(escenas, timings):
        ini, fin = tm["inicio"], tm["inicio"] + tm["duracion"]
        segments, _ = model.transcribe(
            audio_np[int(ini * 16000):int(fin * 16000)],
            language=language,
            word_timestamps=True,
            condition_on_previous_text=False,
            vad_filter=False,
            temperature=0.0,
        )
        raw_words = [
            {
                "word": w.word.strip(),
                "start": ini + float(w.start),
                "end": min(fin, ini + float(w.end)),
                "prob": round(float(getattr(w, "probability", 0.95)), 3),
            }
            for seg in segments for w in seg.words if w.word.strip()
        ] or [{"word": "", "start": ini, "end": fin, "prob": 0.0}]
        aligned += align_words_with_script(raw_words, e["narracion"])

    captions = []
    for i, w in enumerate(aligned):
        start_ms = int(round(w["start"] * 1000))
        end_ms = max(start_ms + 80, int(round(w["end"] * 1000)))
        clean_up = _norm(w["word"]).upper()
        hl = None
        if clean_up in CRIMSON_WORDS:
            hl = "crimson"
        elif clean_up in GOLD_WORDS:
            hl = "gold"
        captions.append({
            "text": ("" if i == 0 else " ") + w["word"],
            "startMs": start_ms,
            "endMs": end_ms,
            "timestampMs": (start_ms + end_ms) // 2,
            "confidence": w["prob"],
            "highlight": hl,
        })
    return captions


def synthesize_scenes_audio(escenas, voice_cfg, work_dir, is_short=False, tts_engine="auto", language="en"):
    import engine
    from dotenv import load_dotenv
    load_dotenv(os.path.join(BASE_DIR, ".env"))

    use_el = (
        tts_engine == "elevenlabs"
        or (tts_engine == "auto" and bool(os.environ.get("ELEVENLABS_API_KEY")) and bool(voice_cfg.get("elevenlabs_voice_id")))
    )
    el_voice_id = voice_cfg.get("elevenlabs_voice_id")
    if use_el:
        import elevenlabs_voice
        if not el_voice_id:
            el_voice_id = elevenlabs_voice.pick_narrator_voice(language)["voice_id"]

    os.makedirs(work_dir, exist_ok=True)
    pausa_s = 0.22 if is_short else 0.40
    cola_s = 0.50 if is_short else 1.00

    sil_path = os.path.join(work_dir, "sil.wav")
    cola_path = os.path.join(work_dir, "cola.wav")
    _run_ffmpeg(["-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", pausa_s, "-acodec", "pcm_s16le", sil_path])
    _run_ffmpeg(["-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", cola_s, "-acodec", "pcm_s16le", cola_path])

    concat_list = []
    timings = []
    t = 0.0
    for idx, e in enumerate(escenas):
        raw_wav = os.path.join(work_dir, f"raw_{e['id']}.wav")
        trim_wav = os.path.join(work_dir, f"voz_{e['id']}.wav")
        if use_el:
            try:
                elevenlabs_voice.synthesize_elevenlabs(
                    e["narracion"],
                    trim_wav,
                    voice_id=el_voice_id,
                    language=language,
                    voice_settings=voice_cfg.get("elevenlabs_settings"),
                )
            except Exception as ex:
                print(f"  [fallback edge-tts] ElevenLabs falló en {e['id']}: {ex}")
                use_el = False
        if not use_el:
            asyncio.run(
                engine.synthesize_voice(
                    e["narracion"],
                    raw_wav,
                    voice=voice_cfg["name"],
                    rate=voice_cfg["rate"],
                    pitch=voice_cfg["pitch"],
                )
            )
            _run_ffmpeg([
                "-i", raw_wav,
                "-af", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05",
                "-ar", "48000", "-ac", "1", "-acodec", "pcm_s16le", trim_wav,
            ])
        pause_file = cola_path if idx == len(escenas) - 1 else sil_path
        pause_dur = cola_s if idx == len(escenas) - 1 else pausa_s
        d = ffprobe_duration(trim_wav) + pause_dur
        timings.append({"id": e["id"], "inicio": round(t, 3), "duracion": round(d, 3)})
        t += d
        concat_list.extend([trim_wav, pause_file])

    lst_path = os.path.join(work_dir, "voz_list.txt")
    with open(lst_path, "w", encoding="utf-8") as f:
        for p in concat_list:
            f.write(f"file '{p.replace(os.sep, '/')}'\n")
    voz_path = os.path.join(work_dir, "voz.wav")
    _run_ffmpeg(["-f", "concat", "-safe", "0", "-i", lst_path, "-acodec", "pcm_s16le", voz_path])
    return voz_path, timings


def mix_master_audio_2pass(voz_path, sfx_cues, out_master_wav):
    """Mezcla voz + bg_dark.mp3 + SFX cues y aplica 2-pass loudnorm a -14.0 LUFS."""
    import sfx_manager

    catalog = sfx_manager.cargar_catalogo()["categories"]
    total = ffprobe_duration(voz_path)
    musica = os.path.join(ASSETS_DIR, "bg_dark.mp3")
    if not os.path.isfile(musica):
        raise FileNotFoundError(f"Falta música de fondo: {musica}")

    # Limitar cues de SFX duplicados muy pegados (<0.6s) para evitar saturación
    clean_cues = []
    last_ms = -1000
    for cue in sorted(sfx_cues, key=lambda c: c["time_ms"]):
        cat = catalog.get(cue["category"])
        if not cat:
            continue
        sfx_file = os.path.join(ASSETS_DIR, cat["file"])
        if not os.path.isfile(sfx_file):
            continue
        if cue["time_ms"] - last_ms < 600 and cue["time_ms"] > 0:
            continue
        clean_cues.append((sfx_file, int(max(0, cue["time_ms"])), float(cat["volume"])))
        last_ms = cue["time_ms"]

    # Paso 1: mezclar a archivo intermedio raw_mix.wav
    raw_mix = out_master_wav + ".raw.wav"
    args = ["-i", voz_path, "-stream_loop", "-1", "-i", musica]
    for sfx_file, _, _ in clean_cues:
        args += ["-i", sfx_file]

    fc_parts = [
        "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=1.0[vo]",
        f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.22,afade=t=in:d=1.2,afade=t=out:st={max(0, total - 2.2):.2f}:d=2.2[mu]",
    ]
    mix_labels = ["[vo]", "[mu]"]
    for idx, (_, delay_ms, vol) in enumerate(clean_cues):
        in_idx = 2 + idx
        lbl = f"[sx{idx}]"
        fc_parts.append(
            f"[{in_idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={vol:.2f},adelay={delay_ms}|{delay_ms}{lbl}"
        )
        mix_labels.append(lbl)

    fc = ";".join(fc_parts) + ";" + "".join(mix_labels) + f"amix=inputs={len(mix_labels)}:duration=first:normalize=0[pre]"
    _run_ffmpeg(args + [
        "-filter_complex", fc, "-map", "[pre]", "-t", f"{total:.3f}",
        "-ar", "48000", "-ac", "2", "-acodec", "pcm_s16le", raw_mix,
    ])

    # Paso 2: 2-pass loudnorm exacto a -14.0 LUFS / TP -1.5 dBFS
    stats = measure_lufs(raw_mix)
    ln_filter = (
        f"loudnorm=I=-14:TP=-1.5:LRA=7:"
        f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:linear=true"
    )
    _run_ffmpeg([
        "-i", raw_mix, "-af", ln_filter,
        "-ar", "48000", "-ac", "2", "-acodec", "pcm_s16le", out_master_wav,
    ])
    if os.path.exists(raw_mix):
        os.remove(raw_mix)
    final_stats = measure_lufs(out_master_wav)
    return final_stats


def prepare_remotion_bundle(
    production_id,
    piece_id,
    fmt,
    marca,
    escenas_guion,
    escenas_plan,
    work_dir,
    base_prod_dir=None,
    short_cover_abs=None,
):
    """Genera audio masterizado -14 LUFS, captions.json y props en remotion-engine/public/active_render/."""
    is_short = fmt == "9:16"
    lang = marca.get("idioma", "es")
    voz_path, timings = synthesize_scenes_audio(escenas_guion, marca["voice"], work_dir, is_short=is_short, language=lang)
    captions = extract_word_captions(voz_path, escenas_guion, timings, language=lang)

    # Limpiar y poblar public/active_render/
    if os.path.isdir(ACTIVE_PUBLIC):
        shutil.rmtree(ACTIVE_PUBLIC)
    os.makedirs(ACTIVE_PUBLIC, exist_ok=True)

    plan_by_id = {s["id"]: s for s in escenas_plan}
    remotion_scenes = []
    sfx_cues = []

    cum_frames = 0
    for idx, (eg, tm) in enumerate(zip(escenas_guion, timings)):
        sp = plan_by_id.get(eg["id"], {})
        archetype = sp.get("archetype", "hero_parallax" if idx == 0 else "kinetic_quote")
        dur_frames = max(15, int(round(tm["duracion"] * FPS)))

        hero_rel = None
        hero_src = sp.get("hero_image_abs")
        if not hero_src and base_prod_dir and sp.get("hero_image_path"):
            cand = os.path.join(base_prod_dir, sp["hero_image_path"])
            if os.path.isfile(cand):
                hero_src = cand
        if hero_src and os.path.isfile(hero_src):
            ext = os.path.splitext(hero_src)[1] or ".png"
            dst_name = f"hero_{eg['id']}{ext}"
            shutil.copyfile(hero_src, os.path.join(ACTIVE_PUBLIC, dst_name))
            hero_rel = f"active_render/{dst_name}"

        # illustration: varias imágenes por escena (L05, L05_b…), cada una copiada a active_render/
        hero_list = []
        for k, rel in enumerate(sp.get("hero_images") or []):
            cand = os.path.join(base_prod_dir, rel) if base_prod_dir else None
            if cand and os.path.isfile(cand):
                dst_name = f"ill_{eg['id']}_{k}{os.path.splitext(cand)[1] or '.png'}"
                shutil.copyfile(cand, os.path.join(ACTIVE_PUBLIC, dst_name))
                hero_list.append(f"active_render/{dst_name}")
        if archetype == "illustration" and not hero_list:
            archetype = "hero_parallax" if hero_rel else "kinetic_quote"

        # Si el arquetipo es hero_parallax pero no hay imagen, degradar a kinetic_quote
        if archetype == "hero_parallax" and not hero_rel:
            archetype = "kinetic_quote"

        remotion_scenes.append({
            "id": eg["id"],
            "fase": eg.get("fase", "ley"),
            "archetype": archetype,
            "startFrame": cum_frames,
            "durationInFrames": dur_frames,
            "capitulo": sp.get("capitulo") or eg.get("capitulo"),
            "lawNumber": sp.get("law_number"),
            "headline": sp.get("headline") or eg.get("capitulo") or eg["narracion"][:48],
            "subheadline": sp.get("subheadline"),
            "heroImage": hero_rel,
            "heroImages": hero_list or None,
            "highlightWords": sp.get("highlight_words", []),
            "diagramNodes": sp.get("diagram_nodes"),
            "comparison": sp.get("comparison"),
            "quote": sp.get("quote"),
            "scale": sp.get("scale"),
            "archive": sp.get("archive"),
            "status": sp.get("status"),
            "duel": sp.get("duel"),
            "dataInsight": sp.get("data_insight"),
        })

        sfx_cat = "hook_impact" if idx == 0 else ARCHETYPE_SFX.get(archetype, "scene_transition")
        sfx_cues.append({"time_ms": int(round(tm["inicio"] * 1000)), "category": sfx_cat})
        cum_frames += dur_frames

    # Masterizar audio -14 LUFS y copiar a public/active_render/
    master_wav = os.path.join(work_dir, "audio_master.wav")
    lufs_stats = mix_master_audio_2pass(voz_path, sfx_cues, master_wav)
    shutil.copyfile(master_wav, os.path.join(ACTIVE_PUBLIC, "audio_master.wav"))

    cover_rel = None
    if is_short and short_cover_abs and os.path.isfile(short_cover_abs):
        shutil.copyfile(short_cover_abs, os.path.join(ACTIVE_PUBLIC, "short_cover.jpg"))
        cover_rel = "active_render/short_cover.jpg"

    colors = marca.get("colors", {})
    props = {
        "productionId": production_id,
        "pieceId": piece_id,
        "format": fmt,
        "language": lang,
        "brandName": marca.get("name", "Watchful Stoic Mind").upper(),
        "fps": FPS,
        "totalDurationInFrames": max(30, cum_frames),
        "palette": {
            "primary": colors.get("primary", "#0B0C10"),
            "gold": colors.get("gold", "#E5C158"),
            "cyan": colors.get("cyan", "#66FCF1"),
            "white": colors.get("white", "#EAEAEA"),
            "crimson": "#E63946",
        },
        "audioMasterPath": "active_render/audio_master.wav",
        "shortCoverPath": cover_rel,
        "scenes": remotion_scenes,
        "captions": captions,
    }

    with open(os.path.join(work_dir, "captions.json"), "w", encoding="utf-8") as f:
        json.dump(captions, f, indent=2, ensure_ascii=False)
    props_work = os.path.join(work_dir, "remotion_props.json")
    props_public = os.path.join(ACTIVE_PUBLIC, "remotion_props.json")
    for p in (props_work, props_public):
        with open(p, "w", encoding="utf-8") as f:
            json.dump(props, f, indent=2, ensure_ascii=False)

    return {
        "props_path": props_public,
        "total_frames": cum_frames,
        "duration_s": round(cum_frames / FPS, 2),
        "word_count": len(captions),
        "lufs": lufs_stats,
        "timings": timings,
    }


def build_pilot_30s():
    """Hito 0: construye el piloto real de 30s para @WatchfulStoicMind (1 hero + 3 arquetipos SVG/duelo)."""
    with open(BRANDS_DB, encoding="utf-8") as f:
        marca = json.load(f)["watchful_stoic_mind"]

    pilot_dir = os.path.join(OUTPUT_DIR, "_pilot_30s")
    work_dir = os.path.join(pilot_dir, "trabajo")
    os.makedirs(work_dir, exist_ok=True)

    # Reutilizar una imagen hero real ya generada de Watchful Stoic Mind
    hero_img = os.path.join(OUTPUT_DIR, "2026-11-17_machiavelli-vs-the-stoics", "imagenes", "L01.png")

    escenas_guion = [
        {
            "id": "P01",
            "fase": "hook",
            "capitulo": "01. THE INVISIBLE TRAP",
            "narracion": "You have been giving away your power every time you reacted on someone else's clock. Today, that ends.",
        },
        {
            "id": "P02",
            "fase": "ley",
            "capitulo": "PSYCHOLOGICAL ARCHITECTURE",
            "narracion": "A manipulator creates artificial urgency to force an emotional reaction. The Stoic breaks the loop with a four second pause.",
        },
        {
            "id": "P03",
            "fase": "ley",
            "capitulo": "MACHIAVELLI VS STOICS",
            "narracion": "Machiavelli relies on fear and pressure to control your choices. Marcus Aurelius relies on silence and detachment to remove all leverage.",
        },
        {
            "id": "P04",
            "fase": "cierre",
            "capitulo": "RULE #1",
            "narracion": "Never explain. Never rush. Observe in silence, and you own the room.",
        },
    ]

    escenas_plan = [
        {
            "id": "P01",
            "archetype": "hero_parallax",
            "capitulo": "01. THE INVISIBLE TRAP",
            "headline": "STOP GIVING AWAY YOUR POWER",
            "hero_image_abs": hero_img if os.path.isfile(hero_img) else None,
        },
        {
            "id": "P02",
            "archetype": "tactic_diagram_svg",
            "capitulo": "PSYCHOLOGICAL ARCHITECTURE",
            "headline": "HOW THE STOIC PAUSE BREAKS THE LOOP",
            "diagram_nodes": [
                {"label": "URGENCY", "sublabel": "Manufactured pressure", "tone": "crimson"},
                {"label": "REACTION", "sublabel": "Loss of control", "tone": "neutral"},
                {"label": "4-SEC PAUSE", "sublabel": "Strategic silence", "tone": "gold"},
                {"label": "SOVEREIGNTY", "sublabel": "Zero leverage left", "tone": "cyan"},
            ],
        },
        {
            "id": "P03",
            "archetype": "machiavelli_stoic_duel",
            "capitulo": "MACHIAVELLI VS STOICS",
            "headline": "FEAR VS STRATEGIC DETACHMENT",
            "comparison": {
                "leftTitle": "MACHIAVELLI'S TRAP",
                "leftItems": ["Uses fear and artificial pressure", "Forces immediate emotional answers"],
                "rightTitle": "STOIC DEFENSE",
                "rightItems": ["Holds calm strategic silence", "Eliminates all emotional leverage"],
            },
        },
        {
            "id": "P04",
            "archetype": "law_chapter_card",
            "law_number": "RULE #1",
            "headline": "NEVER REACT ON THEIR CLOCK",
            "subheadline": "Observe in silence. Keep your sovereignty.",
        },
    ]

    res = prepare_remotion_bundle(
        production_id="_pilot_30s",
        piece_id="pilot_16x9",
        fmt="16:9",
        marca=marca,
        escenas_guion=escenas_guion,
        escenas_plan=escenas_plan,
        work_dir=work_dir,
    )
    print(json.dumps({
        "props_path": res["props_path"],
        "duration_s": res["duration_s"],
        "total_frames": res["total_frames"],
        "word_count": res["word_count"],
        "integrated_lufs": res["lufs"]["input_i"],
        "true_peak_db": res["lufs"]["input_tp"],
    }, indent=2))
    return res


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="VidStudio v2 Whisper-Remotion Bridge")
    ap.add_argument("--pilot", action="store_true", help="Prepara el piloto real de 30s para @WatchfulStoicMind")
    a = ap.parse_args()
    if a.pilot:
        build_pilot_30s()
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
