"""
Observatorio — panel fijo de canales de referencia (mismo método cada vez).

  python observatorio.py actualizar            # mide todos los canales del panel -> snapshot + resumen
  python observatorio.py ficha <video_id>      # datos de un video: stats, Most replayed, comentarios, transcripción

Fuente: yt-dlp (datos públicos, sin cuota ni OAuth) + youtube-transcript-api.
Panel: canales/observatorio/panel.json. Salidas en canales/observatorio/.
"""
import datetime as dt
import json
import os
import statistics
import subprocess
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(BASE, "canales", "observatorio")
PANEL = os.path.join(DIR, "panel.json")
N_VIDEOS = 30          # últimos N largos por canal
HIT_X = 3.0            # hit = vistas >= 3x la mediana del canal


def ytdlp(args):
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "--ignore-errors", "-J", *args],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return None


def medir_canal(c):
    d = ytdlp(["--flat-playlist", "--playlist-end", str(N_VIDEOS),
               f"https://www.youtube.com/channel/{c['id']}/videos"])
    if not d:
        return {**c, "error": "yt-dlp no devolvió datos"}
    vids = [{"id": e.get("id"), "titulo": e.get("title"), "vistas": e.get("view_count") or 0,
             "dur_s": e.get("duration")} for e in d.get("entries") or [] if e]
    vistas = [v["vistas"] for v in vids if v["vistas"]]
    med = int(statistics.median(vistas)) if vistas else 0
    for v in vids:
        v["x_mediana"] = round(v["vistas"] / med, 1) if med else None
    hits = [v for v in vids if med and v["vistas"] >= HIT_X * med]
    durs = [v["dur_s"] for v in vids if v["dur_s"]]
    return {**c, "nombre_yt": d.get("channel") or d.get("title"), "subs": d.get("channel_follower_count"),
            "n": len(vids), "mediana": med, "max": max(vistas) if vistas else 0,
            "hits": len(hits), "tasa_hit": round(len(hits) / len(vids), 2) if vids else 0,
            "dur_mediana_min": round(statistics.median(durs) / 60, 1) if durs else None,
            "videos": vids}


def actualizar():
    panel = json.load(open(PANEL, encoding="utf-8"))
    hoy = dt.date.today().isoformat()
    res = []
    for c in panel["canales"]:
        print("midiendo", c["nombre"], "...", flush=True)
        res.append(medir_canal(c))
    os.makedirs(os.path.join(DIR, "snapshots"), exist_ok=True)
    json.dump({"fecha": hoy, "canales": res}, open(os.path.join(DIR, "snapshots", f"{hoy}.json"), "w",
              encoding="utf-8"), ensure_ascii=False, indent=1)
    L = [f"# Observatorio — {hoy}", "",
         f"Método fijo: últimos {N_VIDEOS} largos por canal; hit = vistas >= {HIT_X}x la mediana del canal.", "",
         "| Canal | Tipo | Subs | Videos | Mediana | Máx | Hits | Tasa | Dur. mediana |",
         "|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        if "error" in r:
            L.append(f"| {r['nombre']} | {r['tipo']} | ERROR: {r['error']} |||||||")
            continue
        L.append(f"| {r['nombre']} | {r['tipo']} | {r['subs'] or '?'} | {r['n']} | {r['mediana']:,} | {r['max']:,} | "
                 f"{r['hits']} | {r['tasa_hit']:.0%} | {r['dur_mediana_min']} min |")
    L += ["", "## Hits (temas con demanda comprobada)", "", "| Vistas | x mediana | Canal | Título | ID |", "|---|---|---|---|---|"]
    todos = [(v, r) for r in res if "videos" in r for v in r["videos"]
             if r["mediana"] and v["vistas"] >= HIT_X * r["mediana"]]
    for v, r in sorted(todos, key=lambda t: -t[0]["vistas"]):
        L.append(f"| {v['vistas']:,} | {v['x_mediana']}x | {r['nombre']} | {v['titulo']} | {v['id']} |")
    open(os.path.join(DIR, "RESUMEN.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


def ficha(vid):
    d = ytdlp(["--skip-download", "--write-comments", "--extractor-args",
               "youtube:max_comments=100,100,0,0;comment_sort=top", f"https://www.youtube.com/watch?v={vid}"])
    if not d:
        sys.exit("yt-dlp no devolvió datos")
    dur = d.get("duration") or 0
    heat = d.get("heatmap") or []
    trans = []
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        trans = [{"t": round(s.start, 1), "txt": s.text} for s in YouTubeTranscriptApi().fetch(vid, languages=["en", "es"])]
    except Exception as e:
        print("transcripción no disponible:", type(e).__name__)
    coms = sorted(d.get("comments") or [], key=lambda c: -(c.get("like_count") or 0))
    out = {"id": vid, "titulo": d.get("title"), "canal": d.get("channel"), "subs": d.get("channel_follower_count"),
           "fecha": d.get("upload_date"), "dur_s": dur, "vistas": d.get("view_count"), "likes": d.get("like_count"),
           "n_comentarios": d.get("comment_count"), "capitulos": d.get("chapters"), "tags": d.get("tags"),
           "heatmap": heat, "comentarios": [{"likes": c.get("like_count"), "txt": c.get("text")} for c in coms],
           "transcripcion": trans}
    os.makedirs(os.path.join(DIR, "fichas"), exist_ok=True)
    json.dump(out, open(os.path.join(DIR, "fichas", f"{vid}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    v, lk = out["vistas"] or 0, out["likes"] or 0
    L = [f"# Ficha: {out['titulo']}", "", f"- Canal: {out['canal']} ({out['subs']} subs) · publicado {out['fecha']}",
         f"- Vistas {v:,} · likes {lk:,} ({lk / v:.1%} de vistas) · comentarios {out['n_comentarios']} · duración {dur // 60}:{dur % 60:02d}", ""]
    if heat:
        L += ["## Most replayed (intensidad 0-1 por tramo)", ""]
        bajos = sorted(heat, key=lambda h: h["value"])[:5]
        altos = sorted(heat, key=lambda h: -h["value"])[:5]
        f = lambda s: f"{int(s) // 60}:{int(s) % 60:02d}"
        L.append("- Picos (lo que la gente repite): " + ", ".join(f"{f(h['start_time'])} ({h['value']:.2f})" for h in altos))
        L.append("- Valles (lo que la gente salta): " + ", ".join(f"{f(h['start_time'])} ({h['value']:.2f})" for h in bajos))
    else:
        L.append("- Most replayed: YouTube no lo muestra para este video.")
    L += ["", "## Gancho (primeros 90 s)", "", " ".join(s["txt"] for s in trans if s["t"] < 90) or "(sin transcripción)", "",
          "## Comentarios con más likes", ""]
    L += [f"- ({c['likes']}) {(c['txt'] or '').replace(chr(10), ' ')[:220]}" for c in out["comentarios"][:25]]
    open(os.path.join(DIR, "fichas", f"{vid}.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "actualizar":
        actualizar()
    elif len(sys.argv) >= 3 and sys.argv[1] == "ficha":
        ficha(sys.argv[2])
    else:
        print(__doc__)
