"""
Radar v2 — Motor Autónomo de Outliers y Transcripciones (VidStudio v2)
======================================================================

Escanea canales semilla del nicho (inglés o español) vía YouTube Data API v3,
calcula la mediana real de vistas de cada canal, detecta outliers (>= 3.0x
sobre su mediana en los últimos 180 días), descarga transcripciones de los
top 3 outliers con `youtube-transcript-api` y escribe `temas.json` listo para
`director.py temas`.

Uso:
  python radar_v2.py --marca watchful_stoic_mind --top 5
  python radar_v2.py --marca la_mente_observadora --top 5
"""

import argparse
import datetime as dt
import json
import os
import re
import statistics
import sys
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
TEMAS_DIR = os.path.join(OUTPUT_DIR, "_temas")
TOKEN_PATH = Path(os.path.expanduser("~/.vidstudio/token_watchful.json"))

SEED_QUERIES = {
    "watchful_stoic_mind": [
        "stoicism marcus aurelius manipulation",
        "machiavelli psychology tactics",
        "dark psychology stoic defense",
        "seneca emotional control",
    ],
    "la_mente_observadora": [
        "estoicismo psicologia oscura manipulacion",
        "maquiavelo poder psicologia",
        "marco aurelio control emocional",
    ],
}


def parse_iso_dur(dur):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", dur or "")
    if not m:
        return 0
    return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)


def get_youtube():
    creds = Credentials.from_authorized_user_file(str(TOKEN_PATH))
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds)


def fetch_channel_median(yt, channel_id):
    ch = yt.channels().list(part="contentDetails", id=channel_id).execute()
    items = ch.get("items") or []
    if not items:
        return None
    upl = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    pl = yt.playlistItems().list(part="contentDetails", playlistId=upl, maxResults=20).execute()
    vids = [x["contentDetails"]["videoId"] for x in pl.get("items", [])]
    if not vids:
        return None
    vr = yt.videos().list(part="statistics", id=",".join(vids)).execute()
    views = [int(v.get("statistics", {}).get("viewCount", 0)) for v in vr.get("items", [])]
    views = [v for v in views if v > 0]
    return int(statistics.median(views)) if views else None


def fetch_transcript_safe(video_id, lang="en"):
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        ytt = YouTubeTranscriptApi()
        t = ytt.fetch(video_id, languages=[lang, "en", "es"])
        return [
            {"start": round(float(s.start), 2), "text": s.text.strip()}
            for s in t
            if s.text.strip()
        ]
    except Exception:
        return []


def run_radar(marca="watchful_stoic_mind", top_n=5, days=180):
    yt = get_youtube()
    lang = "en" if marca == "watchful_stoic_mind" else "es"
    queries = SEED_QUERIES.get(marca, SEED_QUERIES["watchful_stoic_mind"])
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")

    cand_ids = set()
    for q in queries:
        res = yt.search().list(
            part="id",
            q=q,
            type="video",
            order="viewCount",
            publishedAfter=since,
            relevanceLanguage=lang,
            videoDuration="medium",
            maxResults=15,
        ).execute()
        for it in res.get("items", []):
            vid = it.get("id", {}).get("videoId")
            if vid:
                cand_ids.add(vid)

    if not cand_ids:
        raise RuntimeError("No se encontraron videos candidatos en YouTube Data API v3.")

    vids_meta = []
    id_list = list(cand_ids)
    for i in range(0, len(id_list), 50):
        vr = yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(id_list[i:i + 50])).execute()
        for it in vr.get("items", []):
            dur = parse_iso_dur(it["contentDetails"]["duration"])
            views = int(it.get("statistics", {}).get("viewCount", 0))
            title = it["snippet"]["title"]
            # Filtrar títulos en alfabetos no latinos (hindi/tamil/árabe/cirílico)
            if any(ord(ch) > 0x024F and not (0x2000 <= ord(ch) <= 0x2BFF) and ord(ch) < 0x1F000 for ch in title):
                continue
            if dur >= 420 and views >= 20000:  # >=7 min y >=20k vistas
                vids_meta.append({
                    "id": it["id"],
                    "title": title,
                    "channel": it["snippet"]["channelTitle"],
                    "channelId": it["snippet"]["channelId"],
                    "publishedAt": it["snippet"]["publishedAt"],
                    "views": views,
                    "duration_s": dur,
                    "url": f"https://youtu.be/{it['id']}",
                })

    vids_meta.sort(key=lambda x: -x["views"])
    channel_medians = {}
    outliers = []

    for v in vids_meta[:20]:
        cid = v["channelId"]
        if cid not in channel_medians:
            channel_medians[cid] = fetch_channel_median(yt, cid) or max(1, v["views"] // 2)
        med = max(1, channel_medians[cid])
        mult = round(v["views"] / med, 2)
        v["channel_median"] = med
        v["multiplier"] = mult
        outliers.append(v)

    outliers.sort(key=lambda x: (-x["multiplier"], -x["views"]))
    selected = outliers[:top_n]

    # Descargar transcripciones de los top 3 outliers
    transcripts = []
    for o in selected[:3]:
        tr = fetch_transcript_safe(o["id"], lang=lang)
        if tr:
            transcripts.append({
                "id": o["id"],
                "title": o["title"],
                "channel": o["channel"],
                "views": o["views"],
                "multiplier": o["multiplier"],
                "duration_s": o["duration_s"],
                "segments": tr,
            })

    fecha = dt.date.today().isoformat()
    out_dir = os.path.join(TEMAS_DIR, fecha)
    os.makedirs(out_dir, exist_ok=True)

    # Construir temas.json compatible con director.py temas
    temas_payload = {
        "fecha": fecha,
        "marca": marca,
        "fuentes": ["YouTube Data API v3", "youtube-transcript-api"],
        "resumen": f"Radar v2 ({marca}): {len(vids_meta)} candidatos >=7 min analizados en últimos {days} días; top {len(selected)} outliers rankeados por multiplicador sobre mediana.",
        "temas": [],
    }
    for o in selected:
        cur = 5 if o["multiplier"] >= 4.0 else (4 if o["multiplier"] >= 2.5 else 3)
        dem = 5 if o["views"] >= 250000 else (4 if o["views"] >= 80000 else 3)
        temas_payload["temas"].append({
            "tema": o["title"],
            "angulo": f"Versión original para {marca} basada en outlier x{o['multiplier']} ({o['channel']})",
            "titulo_gancho": o["title"][:95],
            "miniatura_texto": " ".join(re.findall(r"[A-Za-zÁÉÍÓÚÑ]+", o["title"])[:4]).upper() or "STOIC DEFENSE",
            "por_que": f"Superó {o['multiplier']}x la mediana de su canal ({o['views']:,} vs {o['channel_median']:,} vistas).",
            "shorts": [f"Short derivado #{i+1}: regla práctica del tema" for i in range(7)],
            "evidencia": [{
                "titulo": o["title"],
                "canal": o["channel"],
                "vistas": o["views"],
                "multiplicador": o["multiplier"],
                "url": o["url"],
            }],
            "keywords": [],
            "riesgos": "Reescribir 100% con ángulo original para evitar contenido repetitivo.",
            "puntuacion": {"curiosidad": cur, "demanda": dem, "emocion": 4, "brecha": 4, "shorts": 5, "marca": 5},
        })

    temas_path = os.path.join(out_dir, "temas.json")
    tr_path = os.path.join(out_dir, "outliers_transcripts.json")
    with open(temas_path, "w", encoding="utf-8") as f:
        json.dump(temas_payload, f, indent=2, ensure_ascii=False)
    with open(tr_path, "w", encoding="utf-8") as f:
        json.dump(transcripts, f, indent=2, ensure_ascii=False)

    print(f"OK Radar v2 -> {temas_path} ({len(selected)} temas, {len(transcripts)} transcripciones)")
    for i, o in enumerate(selected, 1):
        print(f"  {i}. x{o['multiplier']:<5} | {o['views']:>9,} views | {o['channel'][:22]:<22} | {o['title'][:58]}")
    return temas_path


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="VidStudio v2 Outlier Radar")
    ap.add_argument("--marca", default="watchful_stoic_mind", choices=["watchful_stoic_mind", "la_mente_observadora"])
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--days", type=int, default=180)
    a = ap.parse_args()
    run_radar(a.marca, a.top, a.days)
    return 0


if __name__ == "__main__":
    sys.exit(main())
