"""doblar.py: pista de audio en inglés para un largo de La Mente Observadora (mismo video, otra pista).

Necesita guion/guion_en.json (lo escribe Claude: traducción ADAPTADA, no literal, escena por escena):
  {"largo": {"titulo": "...", "descripcion": "...", "escenas": {"L01": "texto en inglés", ...}}}

Qué hace
  1. Lee la duración real de cada escena del render (trabajo/largo/remotion_props.json).
  2. Sintetiza cada escena en inglés (edge-tts, gratis) y la encaja en el hueco de la escena original:
     si sobra, rellena con silencio; si no cabe, acelera hasta 1.25x (más allá avisa: acortar ese texto).
  3. Mezcla música y efectos con los mismos cues que el original y masteriza a -14 LUFS.
  4. Deja largo/audio_en.wav (misma duración que el video) e informe largo/doblaje_en.json.
  --localizar: pone título y descripción en inglés en el video (API, localizations.en).
La pista se sube en Studio (la API no lo permite): Video > Idiomas > Inglés > Audio > Subir.

Uso: python doblar.py output/<produccion> [--voz en-US-ChristopherNeural] [--localizar]
"""
import argparse
import asyncio
import json
import os
import shutil
import subprocess
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(RAIZ)  # vive en legacy/
sys.path.insert(0, RAIZ)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
MAX_TEMPO = 1.25
MARGEN = 0.25  # s de aire al final de cada escena


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, args)], check=True)


def dur(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("--voz", default="en-US-ChristopherNeural")
    ap.add_argument("--rate", default="-4%")
    ap.add_argument("--pitch", default="-2Hz")
    ap.add_argument("--localizar", action="store_true")
    a = ap.parse_args()
    carpeta = os.path.abspath(a.carpeta)
    en = json.load(open(os.path.join(carpeta, "guion", "guion_en.json"), encoding="utf-8"))["largo"]
    props = json.load(open(os.path.join(carpeta, "trabajo", "largo", "remotion_props.json"), encoding="utf-8"))
    fps = props["fps"]
    trabajo = os.path.join(carpeta, "trabajo", "largo_en")
    os.makedirs(trabajo, exist_ok=True)

    import engine
    import whisper_remotion_bridge as wrb

    partes, cues, informe, t = [], [], [], 0.0
    for i, s in enumerate(props["scenes"]):
        hueco = s["durationInFrames"] / fps
        texto = en["escenas"].get(s["id"])
        if not texto:
            sys.exit(f"Falta la traducción de {s['id']} en guion_en.json")
        raw, voz, fit = (os.path.join(trabajo, f"{n}_{s['id']}.wav") for n in ("raw", "voz", "fit"))
        if not os.path.exists(voz):
            asyncio.run(engine.synthesize_voice(texto, raw, voice=a.voz, rate=a.rate, pitch=a.pitch))
            ff("-i", raw, "-af", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,"
               "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse",
               "-ar", 48000, "-ac", 1, "-acodec", "pcm_s16le", voz)
        d = dur(voz)
        util = max(0.5, hueco - MARGEN)
        tempo = max(1.0, d / util)
        aviso = None
        if tempo > MAX_TEMPO:
            aviso = f"no cabe ({d:.1f}s en {hueco:.1f}s): acortar el texto"
            tempo = MAX_TEMPO
        filtro = (f"atempo={tempo:.4f}," if tempo > 1.0 else "") + f"apad,atrim=0:{hueco:.3f}"
        ff("-i", voz, "-af", filtro, "-ar", 48000, "-ac", 1, "-acodec", "pcm_s16le", fit)
        partes.append(fit)
        cat = "hook_impact" if i == 0 else wrb.ARCHETYPE_SFX.get(s["archetype"], "scene_transition")
        cues.append({"time_ms": int(round(t * 1000)), "category": cat})
        informe.append({"id": s["id"], "hueco": round(hueco, 2), "voz": round(d, 2), "tempo": round(tempo, 3),
                        **({"aviso": aviso} if aviso else {})})
        if aviso or tempo > 1.12:
            print(f"  {s['id']}: tempo {tempo:.2f}" + (f" — {aviso}" if aviso else ""))
        t += hueco

    lista = os.path.join(trabajo, "lista.txt")
    with open(lista, "w", encoding="utf-8") as f:
        f.writelines(f"file '{p.replace(os.sep, '/')}'\n" for p in partes)
    voz_total = os.path.join(trabajo, "voz_en.wav")
    ff("-f", "concat", "-safe", 0, "-i", lista, "-acodec", "pcm_s16le", voz_total)
    salida = os.path.join(carpeta, "largo", "audio_en.wav")
    stats = wrb.mix_master_audio_2pass(voz_total, cues, salida)
    total_video = props["totalDurationInFrames"] / fps
    res = {"voz": a.voz, "duracion_audio": round(dur(salida), 2), "duracion_video": round(total_video, 2),
           "lufs": stats, "escenas": informe,
           "no_caben": [x["id"] for x in informe if "aviso" in x]}
    json.dump(res, open(os.path.join(carpeta, "largo", "doblaje_en.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{salida}: {res['duracion_audio']}s (video {res['duracion_video']}s), "
          f"{len(res['no_caben'])} escenas que no caben, LUFS {stats.get('input_i')}")

    if a.localizar:
        import publicar
        from googleapiclient.discovery import build
        pub = json.load(open(os.path.join(carpeta, "publicado.json"), encoding="utf-8"))
        vid = pub["largo"].rstrip("/").split("/")[-1]
        yt = build("youtube", "v3", credentials=publicar.credenciales(interactivo=False))
        v = yt.videos().list(part="snippet,localizations", id=vid).execute()["items"][0]
        sn = v["snippet"]
        sn["defaultLanguage"] = sn.get("defaultLanguage") or "es"
        loc = v.get("localizations", {})
        loc["en"] = {"title": en["titulo"][:100], "description": en["descripcion"][:5000]}
        body = {"id": vid, "snippet": {k: sn[k] for k in ("title", "description", "categoryId", "tags", "defaultLanguage",
                                                          "defaultAudioLanguage") if k in sn},
                "localizations": loc}
        yt.videos().update(part="snippet,localizations", body=body).execute()
        print(f"Título y descripción en inglés puestos en {vid}")


if __name__ == "__main__":
    main()
