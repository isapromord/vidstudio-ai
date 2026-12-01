"""Informe semanal con datos DUROS de YouTube (sin estimaciones de terceros).

Uso:
  python reporte.py                      # La Mente Observadora (español)
  python reporte.py --perfil watchful    # Watchful Stoic Mind (inglés)

Fuentes (todas oficiales de YouTube):
  - Data API v3: suscriptores, lista de videos, duración y fechas.
  - Analytics API v2: vistas, horas, retención (% visto) y suscriptores por video; fuentes de tráfico.
  - Reporting API (job channel_reach_basic_a1): impresiones y CTR de la miniatura. Llega con ~48 h de retraso.

Salida: canales/reportes/<fecha>_<canal>.md y .json
"""
import argparse, csv, datetime as dt, io, json, os, statistics, sys

import publicar

CANALES = {None: ("la_mente_observadora", "La Mente Observadora (español)"),
           "watchful": ("watchful_stoic_mind", "Watchful Stoic Mind (inglés)")}
SHORT_MAX_S = 180          # los Shorts duran hasta 3 min
MIN_IMPRESIONES = 1000     # por debajo, el CTR no se interpreta
MIN_VISTAS = 100           # por debajo, la retención no se interpreta
YPP = {"subs": 1000, "horas": 4000, "shorts_90d": 10_000_000}  # hasta 2027-01-31; desde 2027-02-01: 8,000 h / 20M


def iso_dur(s):
    import re
    m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s)
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + se


def videos_del_canal(yt):
    ch = yt.channels().list(part="contentDetails,statistics,snippet", mine=True).execute()["items"][0]
    up = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, tok = [], None
    while True:
        r = yt.playlistItems().list(part="contentDetails", playlistId=up, maxResults=50, pageToken=tok).execute()
        ids += [i["contentDetails"]["videoId"] for i in r["items"]]
        tok = r.get("nextPageToken")
        if not tok:
            break
    vids = {}
    for i in range(0, len(ids), 50):
        for v in yt.videos().list(part="snippet,contentDetails,status", id=",".join(ids[i:i + 50])).execute()["items"]:
            dur = iso_dur(v["contentDetails"]["duration"])
            vids[v["id"]] = {"titulo": v["snippet"]["title"], "publicado": v["snippet"]["publishedAt"][:10],
                             "estado": v["status"]["privacyStatus"], "dur": dur,
                             "tipo": "short" if dur <= SHORT_MAX_S else "largo"}
    return ch, vids


def q(an, **kw):
    r = an.reports().query(ids="channel==MINE", **kw).execute()
    cols = [h["name"] for h in r.get("columnHeaders", [])]
    return [dict(zip(cols, row)) for row in r.get("rows", [])]


def reach(perfil, interactivo=True):
    """Impresiones y CTR por video desde la Reporting API. Devuelve ({video: {...}}, nota)."""
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaIoBaseDownload
    rp = build("youtubereporting", "v1", credentials=publicar.credenciales(perfil, interactivo))
    jobs = [j for j in rp.jobs().list().execute().get("jobs", []) if j["reportTypeId"] == "channel_reach_basic_a1"]
    if not jobs:
        rp.jobs().create(body={"reportTypeId": "channel_reach_basic_a1", "name": "reach_basic"}).execute()
        return {}, "Job de Reach creado hoy; el CTR estará en ~48 h."
    reps = rp.jobs().reports().list(jobId=jobs[0]["id"]).execute().get("reports", [])
    if not reps:
        return {}, f"Job de Reach activo desde {jobs[0]['createTime'][:10]}, todavía sin informes (tardan ~48 h)."
    agg = {}
    for rep in reps:
        buf = io.BytesIO()
        req = rp.media().download_media(resourceName=" ")
        req.uri = rep["downloadUrl"]  # patrón del ejemplo oficial de la Reporting API
        dl = MediaIoBaseDownload(buf, req, chunksize=1 << 20)
        done = False
        while not done:
            _, done = dl.next_chunk()
        for row in csv.DictReader(io.StringIO(buf.getvalue().decode("utf-8"))):
            imp = float(row.get("video_thumbnail_impressions") or 0)
            ctr = float(row.get("video_thumbnail_impressions_ctr") or 0)
            a = agg.setdefault(row["video_id"], {"imp": 0.0, "clics": 0.0})
            a["imp"] += imp
            a["clics"] += imp * ctr
    for a in agg.values():
        a["ctr"] = a["clics"] / a["imp"] * 100 if a["imp"] else None
    fechas = sorted(r["startTime"][:10] for r in reps)
    return agg, f"Reach: {len(reps)} informes diarios ({fechas[0]} a {fechas[-1]})."


def med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--perfil")
    ap.add_argument("--dias", type=int, default=28, help="ventana para la tabla por video")
    ap.add_argument("--no-interactivo", action="store_true",
                    help="no abre el navegador: si el token falla escribe canales/reportes/ALERTA.json y sale con código 2")
    a = ap.parse_args()
    alerta = os.path.join("canales", "reportes", "ALERTA.json")
    try:
        return generar(a)
    except publicar.TokenInvalido as e:
        os.makedirs(os.path.dirname(alerta), exist_ok=True)
        json.dump({"fecha": dt.datetime.now().isoformat(timespec="minutes"), "tipo": "token", "detalle": str(e)},
                  open(alerta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("ALERTA:", e)
        return 2


def generar(a):
    inter = not a.no_interactivo
    slug, nombre = CANALES[a.perfil]
    hoy = dt.date.today()
    yt, an = publicar.servicio(a.perfil, inter), publicar.analytics(a.perfil, inter)
    ch, vids = videos_del_canal(yt)
    subs = int(ch["statistics"]["subscriberCount"])
    d = lambda n: (hoy - dt.timedelta(days=n)).isoformat()

    # Progreso YPP (aprox.: horas de largos públicos en 365 días; YouTube excluye además directos borrados, etc.)
    largos_ids = [i for i, v in vids.items() if v["tipo"] == "largo"]
    tipo = {r["creatorContentType"]: r for r in q(an, startDate=d(365), endDate=hoy.isoformat(),
            metrics="views,estimatedMinutesWatched", dimensions="creatorContentType")}
    horas_largo = tipo.get("videoOnDemand", {}).get("estimatedMinutesWatched", 0) / 60
    shorts90 = {r["creatorContentType"]: r for r in q(an, startDate=d(90), endDate=hoy.isoformat(),
                metrics="views", dimensions="creatorContentType")}.get("shorts", {}).get("views", 0)

    # Semana vs semana anterior
    def semana(ini, fin):
        r = q(an, startDate=ini, endDate=fin, metrics="views,estimatedMinutesWatched,subscribersGained,subscribersLost",
              dimensions="creatorContentType")
        s = {"views": 0, "subs": 0, "horas_largo": 0.0}
        for x in r:
            s["views"] += x["views"]
            s["subs"] += x["subscribersGained"] - x["subscribersLost"]
            if x["creatorContentType"] == "videoOnDemand":
                s["horas_largo"] += x["estimatedMinutesWatched"] / 60
        return s
    s_act, s_ant = semana(d(7), d(1)), semana(d(14), d(8))

    # Por video
    pv = {r["video"]: r for r in q(an, startDate=d(a.dias), endDate=hoy.isoformat(), dimensions="video",
          metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained",
          sort="-views", maxResults=200)}
    try:
        rch, nota_reach = reach(a.perfil, inter)
    except publicar.TokenInvalido:
        raise
    except Exception as e:
        rch, nota_reach = {}, f"Reach no disponible: {str(e)[:120]}"

    # Fuentes de tráfico de los largos
    try:
        trafico = q(an, startDate=d(a.dias), endDate=hoy.isoformat(), metrics="views",
                    dimensions="insightTrafficSourceType", filters="creatorContentType==videoOnDemand", sort="-views")
    except Exception:
        trafico = []

    filas = []
    for vid, v in vids.items():
        m = pv.get(vid, {})
        r = rch.get(vid, {})
        filas.append({"id": vid, **v, "vistas": m.get("views", 0), "horas": round(m.get("estimatedMinutesWatched", 0) / 60, 1),
                      "avd": m.get("averageViewDuration"), "pct": m.get("averageViewPercentage"),
                      "subs": m.get("subscribersGained", 0), "imp": r.get("imp"), "ctr": r.get("ctr")})
    filas.sort(key=lambda f: f["publicado"], reverse=True)
    recientes = [f for f in filas if f["publicado"] >= d(a.dias) or f["vistas"]]

    def diag(f):
        if f["tipo"] != "largo":
            return ""
        if f["imp"] is not None and f["imp"] >= MIN_IMPRESIONES and f["ctr"] is not None and f["ctr"] < 4:
            return "CTR bajo → miniatura/título"
        if f["vistas"] >= MIN_VISTAS and f["pct"] is not None and f["pct"] < 30:
            return "retención baja → gancho/ritmo"
        if f["imp"] is not None and f["imp"] < MIN_IMPRESIONES:
            return "pocas impresiones → tema/distribución"
        if f["imp"] is None:
            return "sin CTR aún"
        return "OK"

    L = [f"# Informe semanal — {nombre}", f"Generado {hoy.isoformat()}. Datos duros de YouTube (Data, Analytics y Reporting API). {nota_reach}", "",
         "## Progreso a monetizar (YPP)",
         "| Requisito | Actual | Meta | % |", "|---|---|---|---|",
         f"| Suscriptores | {subs:,} | {YPP['subs']:,} | {subs / YPP['subs'] * 100:.1f} % |",
         f"| Horas de largos (365 d, aprox.) | {horas_largo:,.0f} | {YPP['horas']:,} | {horas_largo / YPP['horas'] * 100:.1f} % |",
         f"| Vistas de Shorts (90 d) | {shorts90:,} | {YPP['shorts_90d']:,} | {shorts90 / YPP['shorts_90d'] * 100:.2f} % |",
         "Desde 2027-02-01 las metas para nuevos canales suben a 8,000 h o 20M vistas de Shorts.", "",
         "## Esta semana vs la anterior", "| | Últimos 7 d | 7 d previos |", "|---|---|---|",
         f"| Vistas | {s_act['views']:,} | {s_ant['views']:,} |",
         f"| Horas de largos | {s_act['horas_largo']:.1f} | {s_ant['horas_largo']:.1f} |",
         f"| Suscriptores netos | {s_act['subs']:+} | {s_ant['subs']:+} |", ""]
    for tipo_v, titulo in (("largo", "Largos"), ("short", "Shorts")):
        fs = [f for f in recientes if f["tipo"] == tipo_v]
        if not fs:
            continue
        mv = med([f["vistas"] for f in fs])
        L += [f"## {titulo} (últimos {a.dias} d) — mediana de vistas {mv:,.0f}" if mv is not None else f"## {titulo}",
              "| Publicado | Título | Dur | Vistas | vs mediana | % visto | Vista media | Impr. | CTR | Subs | Diagnóstico |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        for f in fs:
            rel = f"{f['vistas'] / mv:.1f}x" if mv else "—"
            L.append(f"| {f['publicado']} | {f['titulo'][:55]} | {f['dur'] // 60}:{f['dur'] % 60:02d} | {f['vistas']:,} | {rel} | "
                     f"{'%.0f %%' % f['pct'] if f['pct'] is not None else '—'} | "
                     f"{'%d:%02d' % divmod(int(f['avd']), 60) if f['avd'] else '—'} | "
                     f"{'%d' % f['imp'] if f['imp'] is not None else '—'} | {'%.1f %%' % f['ctr'] if f['ctr'] is not None else '—'} | "
                     f"{f['subs']} | {diag(f)} |")
        L.append("")
    if trafico:
        tot = sum(t["views"] for t in trafico) or 1
        L += [f"## De dónde vienen las vistas de los largos ({a.dias} d)", "| Fuente | Vistas | % |", "|---|---|---|"]
        L += [f"| {t['insightTrafficSourceType']} | {t['views']:,} | {t['views'] / tot * 100:.0f} % |" for t in trafico]
        L.append("")
    L += ["## Reglas de lectura",
          f"- CTR solo se interpreta con ≥{MIN_IMPRESIONES:,} impresiones; retención solo con ≥{MIN_VISTAS} vistas. Por debajo = sin señal.",
          "- Diagnóstico de largos: CTR < 4 % → miniatura/título; % visto < 30 → gancho/ritmo; pocas impresiones → tema o distribución.",
          "- Se compara contra la mediana del propio canal, no en absoluto. Una decisión por semana."]

    out = os.path.join("canales", "reportes")
    os.makedirs(out, exist_ok=True)
    base = os.path.join(out, f"{hoy.isoformat()}_{slug}")
    open(base + ".md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    json.dump({"fecha": hoy.isoformat(), "canal": nombre, "subs": subs, "horas_largo_365": horas_largo,
               "shorts_90d": shorts90, "semana": s_act, "semana_anterior": s_ant, "videos": filas,
               "trafico_largos": trafico, "nota_reach": nota_reach},
              open(base + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    alerta = os.path.join(out, "ALERTA.json")
    if os.path.exists(alerta):
        os.remove(alerta)  # la alerta anterior quedó resuelta
    print(base + ".md")


if __name__ == "__main__":
    sys.exit(main())
