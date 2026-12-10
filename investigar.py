"""investigar.py: investigación de temas gratis para La Mente Observadora (sustituto de vidIQ).

Qué hace
  1. Outliers (YouTube Data API v3): search.list por cada keyword del nicho + vídeos
     recientes de canales rivales; filtra español y últimos N días; calcula
     multiplicador = vistas / mediana de vistas recientes del canal (mismo formato).
     Separa largos y Shorts (duración <= 180 s).
  2. Snapshots diarios en output/_investigacion/<fecha>/snapshot.json: con dos días o
     más calcula velocidad real (vistas/hora entre snapshots) y marca lo que acelera.
     Sin snapshot previo usa vistas/hora desde la publicación.
  3. Google Trends (pytrends, gprop='youtube', geos hispanos): tendencia RELATIVA 0-100
     de cada keyword (no es volumen). Si Google bloquea (429) se avisa y se sigue.
  4. Autocompletado de YouTube (suggestqueries, ds=yt): lo que escribe la gente.
  5. Borrador output/_temas/<fecha>/candidatos.json con el esquema de temas.json
     (evidencia real con url/vistas/multiplicador). tema/ángulo/título/miniatura y la
     puntuación quedan vacíos: los decide Claude/el usuario. Nada se inventa.

Uso
  python investigar.py                     # hoy, con la config por defecto
  python investigar.py --fecha 2026-11-11 --presupuesto 1500
  python investigar.py --simular           # sin red ni clave (datos falsos marcados SIMULADO)
  Opciones: --config RUTA  --dias N  --sin-trends  --sin-autocompletar  --sin-cache

Clave
  Sin YOUTUBE_API_KEY usa el token OAuth del canal (el de publicar.py). Opcional:
  pon tu clave de YouTube Data API v3 en el archivo .env de la raíz del repo como
  YOUTUBE_API_KEY=...   (el script nunca la imprime). Google Cloud Console > APIs >
  "YouTube Data API v3" > Credenciales > Clave de API.

Cuota
  10.000 unidades/día por proyecto. search.list = 100; videos/channels/playlistItems = 1.
  --presupuesto (o "presupuesto_unidades" en la config) limita el gasto de cada corrida;
  el gasto diario (hora del Pacífico) se apunta en output/_investigacion/_cuota.json.
  Las respuestas se guardan en output/_investigacion/_cache/ y no vuelven a gastar
  cuota mientras estén vigentes ("cache_horas" en la config).

Dependencias: requests, python-dotenv (opcional), pytrends (opcional: pip install pytrends).
Config: canales/investigacion_mente_observadora.json (keywords, canales rivales, geos…).
La pestaña Investigación de YouTube Studio no tiene API: revisarla a mano.
"""

import argparse
import datetime as dt
import hashlib
import json
import os
import random
import re
import statistics
import sys
import time
import unicodedata

ROOT = os.path.dirname(os.path.abspath(__file__))
CONFIG_DEF = os.path.join(ROOT, "canales", "investigacion_mente_observadora.json")
OUT = os.path.join(ROOT, "output")
API = "https://www.googleapis.com/youtube/v3/"
COSTE = {"search": 100, "videos": 1, "channels": 1, "playlistItems": 1}
CUOTA_DIARIA = 10000

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


# ----------------------------------------------------------------- utilidades
def ahora():
    return dt.datetime.now(dt.timezone.utc)


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def fecha_pacifico():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()
    except Exception:
        return (ahora() - dt.timedelta(hours=8)).date().isoformat()


def duracion_seg(s):
    m = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", s or "")
    if not m:
        return 0
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + se


def leer_json(ruta, defecto=None):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defecto


def escribir_json(ruta, datos):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)
    os.replace(tmp, ruta)


def normal(txt):
    txt = unicodedata.normalize("NFD", (txt or "").lower())
    return "".join(c for c in txt if unicodedata.category(c) != "Mn")


STOP_ES = set("el la los las de del que y en un una por con para como su sus no se lo al es te tu tus mas pero cuando porque esta este esto son ser muy sin sobre".split())
STOP_EN = set("the and of to in is you your for this that with how why what are be it on not".split())


def tokens(txt):
    return [w for w in re.findall(r"[a-zñ0-9]+", normal(txt)) if len(w) > 2 and w not in STOP_ES]


def es_espanol(snip, idioma="es"):
    for k in ("defaultAudioLanguage", "defaultLanguage"):
        lang = (snip.get(k) or "").lower()
        if lang:
            return lang.startswith(idioma)
    texto = f"{snip.get('title', '')} {snip.get('description', '')[:400]}"
    palabras = re.findall(r"[a-záéíóúñü]+", texto.lower())
    es = sum(w in STOP_ES for w in palabras) + 2 * len(re.findall(r"[áéíóúñ¿¡]", texto.lower()))
    en = sum(w in STOP_EN for w in palabras)
    return es > en


class SinPresupuesto(Exception):
    pass


class CuotaAgotada(Exception):
    pass


# ------------------------------------------------------------ cliente YouTube
class YouTube:
    """Cliente mínimo de la Data API v3 con caché en disco y control de cuota."""

    def __init__(self, clave, base, presupuesto, cache_horas, usar_cache=True, cred=None):
        self.clave = clave or ""
        self.cred = cred
        self.cache_dir = os.path.join(base, "_cache")
        self.ruta_cuota = os.path.join(base, "_cuota.json")
        self.presupuesto = presupuesto
        self.cache_horas = cache_horas
        self.usar_cache = usar_cache
        self.gastado = 0
        self.llamadas = {"red": 0, "cache": 0}
        self.por_endpoint = {}
        self.agotada = False

    def _cuota_hoy(self):
        return (leer_json(self.ruta_cuota, {}) or {}).get(fecha_pacifico(), 0)

    def _apuntar(self, unidades):
        d = leer_json(self.ruta_cuota, {}) or {}
        hoy = fecha_pacifico()
        d[hoy] = d.get(hoy, 0) + unidades
        escribir_json(self.ruta_cuota, d)

    def _http(self, endpoint, params):
        import requests
        p, cab = dict(params), {}
        if self.clave:
            p["key"] = self.clave
        else:  # sin clave: usa el token OAuth del canal (el mismo de publicar.py), sin mostrarlo
            if not self.cred.valid:
                from google.auth.transport.requests import Request
                self.cred.refresh(Request())
            cab["Authorization"] = "Bearer " + self.cred.token
        try:
            r = requests.get(API + endpoint, params=p, headers=cab, timeout=30)
        except Exception as e:
            raise RuntimeError(f"YouTube API {endpoint}: {type(e).__name__}: {str(e).replace(self.clave, '***')}")
        if r.status_code != 200:
            try:
                err = r.json().get("error", {})
                motivo = ",".join(x.get("reason", "") for x in err.get("errors", []))
                msg = err.get("message", r.text[:300])
            except ValueError:
                motivo, msg = "", r.text[:300]
            msg = f"YouTube API {endpoint}: HTTP {r.status_code} [{motivo}] {msg}".replace(self.clave, "***")
            if "quotaExceeded" in motivo or "dailyLimitExceeded" in motivo:
                raise CuotaAgotada(msg)
            raise RuntimeError(msg)
        return r.json()

    def get(self, endpoint, params, tipo_cache=None):
        tipo_cache = tipo_cache or endpoint
        clave_c = hashlib.sha1(json.dumps([endpoint, params], sort_keys=True).encode()).hexdigest()
        ruta_c = os.path.join(self.cache_dir, tipo_cache, clave_c + ".json")
        ttl = float(self.cache_horas.get(tipo_cache, 6)) * 3600
        if self.usar_cache:
            c = leer_json(ruta_c)
            if c and time.time() - c.get("t", 0) < ttl:
                self.llamadas["cache"] += 1
                return c["data"]
        if self.agotada:
            raise CuotaAgotada("Cuota diaria de la API agotada en esta corrida.")
        coste = COSTE.get(endpoint, 1)
        if self.gastado + coste > self.presupuesto:
            raise SinPresupuesto(f"presupuesto de {self.presupuesto} unidades alcanzado")
        if self._cuota_hoy() + coste > CUOTA_DIARIA:
            raise SinPresupuesto(f"ya se gastaron {self._cuota_hoy()} de {CUOTA_DIARIA} unidades hoy (hora del Pacífico)")
        try:
            data = self._http(endpoint, params)
        except CuotaAgotada:
            self.agotada = True
            raise
        finally:
            # Google cobra la llamada aunque falle
            self.gastado += coste
            self.por_endpoint[endpoint] = self.por_endpoint.get(endpoint, 0) + coste
            self.llamadas["red"] += 1
            self._apuntar(coste)
        escribir_json(ruta_c, {"t": time.time(), "data": data})
        return data

    def resumen(self):
        return {"gastadas_esta_corrida": self.gastado, "presupuesto": self.presupuesto,
                "por_endpoint": self.por_endpoint, "llamadas_red": self.llamadas["red"],
                "llamadas_cache": self.llamadas["cache"],
                "gastadas_hoy_total": self._cuota_hoy(), "cuota_diaria": CUOTA_DIARIA}


class YouTubeSimulado(YouTube):
    """Mismas rutas de código, pero las respuestas se fabrican en local (sin red)."""

    def __init__(self, *a, fecha="2026-01-01", **k):
        super().__init__("SIMULADO", *a, **k)
        self.dia = dt.date.fromisoformat(fecha).toordinal()

    @staticmethod
    def _rng(*partes):
        return random.Random(hashlib.md5("|".join(map(str, partes)).encode()).hexdigest())

    def _video(self, vid):
        r = self._rng("v", vid)
        canal = f"UCSIM{r.randint(1, 12):02d}"
        corto = r.random() < 0.45
        base = r.choice([800, 2000, 5000, 9000, 15000])
        if r.random() < 0.15:
            base *= r.choice([5, 12, 30])          # outliers
        edad = r.randint(1, 28)
        crece = 1 + 0.08 * (self.dia % 1000) / 10 * r.random()
        tema = r.choice(["Marco Aurelio", "el narcisista", "la sombra de Jung", "Maquiavelo", "la manipulación"])
        return {"id": vid, "snippet": {
            "title": f"[SIMULADO] Lo que nadie te dice sobre {tema} #{vid[-3:]}",
            "description": "vídeo de prueba", "channelId": canal, "channelTitle": f"Canal Simulado {canal[-2:]}",
            "publishedAt": iso(ahora() - dt.timedelta(days=edad)), "defaultAudioLanguage": "es"},
            "statistics": {"viewCount": str(int(base * crece))},
            "contentDetails": {"duration": f"PT{r.randint(20, 59)}S" if corto else f"PT{r.randint(8, 25)}M{r.randint(0, 59)}S"}}

    def _http(self, endpoint, params):
        if endpoint == "search":
            r = self._rng("s", params.get("q"))
            ids = [f"SIM{hashlib.md5((params['q'] + str(i)).encode()).hexdigest()[:8]}" for i in range(12)]
            return {"pageInfo": {"totalResults": r.randint(5000, 900000)}, "items": [{"id": {"videoId": i}} for i in ids]}
        if endpoint == "channels":
            ids = (params.get("id") or "").split(",") if params.get("id") else [
                "UCSIM%02d" % (self._rng("h", params.get("forHandle")).randint(1, 12))]
            return {"items": [{"id": c, "snippet": {"title": f"Canal Simulado {c[-2:]}"},
                               "statistics": {"subscriberCount": str(self._rng("c", c).randint(500, 300000))},
                               "contentDetails": {"relatedPlaylists": {"uploads": "UU" + c[2:]}}} for c in ids if c]}
        if endpoint == "playlistItems":
            pl = params["playlistId"]
            n = int(params.get("maxResults", 30))
            return {"items": [{"contentDetails": {"videoId": f"SIM{hashlib.md5((pl + str(i)).encode()).hexdigest()[:8]}"}}
                              for i in range(n)]}
        if endpoint == "videos":
            return {"items": [self._video(v) for v in params["id"].split(",") if v]}
        return {"items": []}


# ------------------------------------------------------------- recolección API
def lotes(xs, n=50):
    xs = list(xs)
    for i in range(0, len(xs), n):
        yield xs[i:i + n]


def obtener_videos(yt, ids, avisos):
    """videos.list en lotes de 50. Devuelve {id: item}."""
    res = {}
    for lote in lotes(sorted(set(ids))):
        try:
            d = yt.get("videos", {"part": "snippet,statistics,contentDetails", "id": ",".join(lote), "maxResults": 50})
        except (SinPresupuesto, CuotaAgotada, RuntimeError) as e:
            avisos.append(f"videos.list: {e}")
            break
        for it in d.get("items", []):
            res[it["id"]] = it
    return res


def resolver_canales(yt, refs, avisos):
    """@handles o IDs UC… -> {channelId: item de channels.list}."""
    out, ids = {}, [r for r in refs if r.startswith("UC")]
    for h in [r for r in refs if not r.startswith("UC")]:
        try:
            d = yt.get("channels", {"part": "snippet,statistics,contentDetails", "forHandle": h.lstrip("@")})
        except (SinPresupuesto, CuotaAgotada, RuntimeError) as e:
            avisos.append(f"channels.list {h}: {e}")
            continue
        if d.get("items"):
            it = d["items"][0]
            out[it["id"]] = it
        else:
            avisos.append(f"Canal rival no encontrado: {h}")
    out.update(datos_canales(yt, ids, avisos))
    return out


def datos_canales(yt, ids, avisos):
    out = {}
    for lote in lotes(sorted(set(ids))):
        try:
            d = yt.get("channels", {"part": "snippet,statistics,contentDetails", "id": ",".join(lote), "maxResults": 50})
        except (SinPresupuesto, CuotaAgotada, RuntimeError) as e:
            avisos.append(f"channels.list: {e}")
            break
        for it in d.get("items", []):
            out[it["id"]] = it
    return out


def recientes_canal(yt, canal_item, n, avisos):
    pl = canal_item.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
    if not pl:
        return []
    try:
        d = yt.get("playlistItems", {"part": "contentDetails", "playlistId": pl, "maxResults": min(50, n)},
                   tipo_cache="playlist")
    except (SinPresupuesto, CuotaAgotada, RuntimeError) as e:
        avisos.append(f"playlistItems {canal_item.get('id')}: {e}")
        return []
    return [it["contentDetails"]["videoId"] for it in d.get("items", [])]


def info_video(it, max_shorts):
    sn, st = it.get("snippet", {}), it.get("statistics", {})
    seg = duracion_seg(it.get("contentDetails", {}).get("duration"))
    return {"id": it["id"], "titulo": sn.get("title", ""), "canal": sn.get("channelTitle", ""),
            "canal_id": sn.get("channelId", ""), "publicado": sn.get("publishedAt", ""),
            "vistas": int(st.get("viewCount", 0) or 0), "duracion_seg": seg,
            "formato": "short" if 0 < seg <= max_shorts else "largo",
            "url": f"https://www.youtube.com/{'shorts/' if 0 < seg <= max_shorts else 'watch?v='}{it['id']}"}


def asignar_keyword(titulo, keywords):
    tt = set(tokens(titulo))
    mejor, puntos = None, 0
    for kw in keywords:
        kt = tokens(kw)
        if not kt:
            continue
        p = sum(t in tt for t in kt) / len(kt)
        if p > puntos:
            mejor, puntos = kw, p
    return mejor if puntos >= 0.5 else None


def investigar_youtube(yt, cfg, fecha_ref, previos, avisos):
    dias = int(cfg.get("dias", 30))
    desde = ahora() - dt.timedelta(days=dias)
    idioma = cfg.get("idioma", "es")
    max_sh = int(cfg.get("max_shorts_seg", 180))
    keywords = cfg.get("keywords", [])
    origen = {}        # video_id -> set(keywords)
    total_kw = {}      # keyword -> totalResults (aprox.)

    # 1) búsqueda por keyword (100 u. cada una: las más caras van primero)
    for kw in keywords:
        p = {"part": "id", "q": kw, "type": "video", "order": "viewCount", "publishedAfter": iso(desde),
             "relevanceLanguage": idioma, "maxResults": int(cfg.get("max_resultados_busqueda", 50))}
        if cfg.get("region_busqueda"):
            p["regionCode"] = cfg["region_busqueda"]
        try:
            d = yt.get("search", p)
        except (SinPresupuesto, CuotaAgotada, RuntimeError) as e:
            avisos.append(f"search.list '{kw}': {e}")
            if isinstance(e, (SinPresupuesto, CuotaAgotada)):
                break
            continue
        total_kw[kw] = d.get("pageInfo", {}).get("totalResults")
        for it in d.get("items", []):
            vid = it.get("id", {}).get("videoId")
            if vid:
                origen.setdefault(vid, set()).add(kw)

    # 2) canales rivales: últimas subidas
    rivales = resolver_canales(yt, cfg.get("canales_rivales", []), avisos)
    for cid, it in rivales.items():
        for vid in recientes_canal(yt, it, 50, avisos):
            origen.setdefault(vid, set()).add("@rival")

    # 3) seguimiento: outliers del snapshot anterior (para medir velocidad)
    if previos:
        ult = previos[0][1].get("videos", {})
        for vid, v in ult.items():
            if v.get("multiplicador") and v["multiplicador"] >= cfg.get("umbral_multiplicador", 3):
                origen.setdefault(vid, set()).add("@seguimiento")

    items = obtener_videos(yt, origen, avisos)
    videos = {}
    descartados = {"idioma": 0, "antiguo": 0, "propio": 0}
    for vid, it in items.items():
        v = info_video(it, max_sh)
        if v["canal_id"] == cfg.get("canal_propio"):
            descartados["propio"] += 1
            continue
        if not es_espanol(it.get("snippet", {}), idioma):
            descartados["idioma"] += 1
            continue
        if v["publicado"] and parse_iso(v["publicado"]) < desde:
            descartados["antiguo"] += 1
            continue
        kws = [k for k in origen.get(vid, ()) if not k.startswith("@")]
        v["keywords"] = kws or ([asignar_keyword(v["titulo"], keywords)] if asignar_keyword(v["titulo"], keywords) else [])
        v["fuente"] = sorted(origen.get(vid, ()))
        videos[vid] = v

    # 4) mediana por canal (prioriza canales con más vistas en candidatos)
    por_canal = {}
    for v in videos.values():
        por_canal[v["canal_id"]] = max(por_canal.get(v["canal_id"], 0), v["vistas"])
    canales_ids = sorted(por_canal, key=lambda c: -por_canal[c])[:int(cfg.get("max_canales_mediana", 120))]
    faltan = [c for c in canales_ids if c not in rivales]
    info_c = dict(rivales)
    info_c.update(datos_canales(yt, faltan, avisos))
    n_med = int(cfg.get("videos_por_canal_mediana", 30))
    recientes = {}
    for c in canales_ids:
        if c in info_c:
            recientes[c] = recientes_canal(yt, info_c[c], n_med, avisos)
    todos = {vid for ids in recientes.values() for vid in ids} - set(items)
    items_c = obtener_videos(yt, todos, avisos)
    items_c.update(items)
    for v in videos.values():
        c = v["canal_id"]
        v["subs"] = int(info_c.get(c, {}).get("statistics", {}).get("subscriberCount", 0) or 0) or None
        hist = [info_video(items_c[x], max_sh) for x in recientes.get(c, []) if x in items_c and x != v["id"]]
        mismo = [h["vistas"] for h in hist if h["formato"] == v["formato"]]
        base = mismo if len(mismo) >= 3 else [h["vistas"] for h in hist]
        if len(base) >= 3:
            med = statistics.median(base)
            v["mediana_canal"] = int(med)
            v["multiplicador"] = round(v["vistas"] / med, 1) if med > 0 else None
            v["base_mediana"] = f"{len(base)} vídeos {'del mismo formato' if base is mismo else 'recientes'}"
        else:
            v["mediana_canal"] = v["multiplicador"] = None
    return videos, total_kw, descartados


# ---------------------------------------------------------------- velocidad
def snapshots_previos(base, fecha):
    out = []
    if not os.path.isdir(base):
        return out
    for d in sorted(os.listdir(base), reverse=True):
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) and d < fecha:
            s = leer_json(os.path.join(base, d, "snapshot.json"))
            if s:
                out.append((d, s))
    return out


def calcular_velocidad(videos, previos, t_ahora):
    for v in videos.values():
        prev = next(((d, s["videos"][v["id"]]) for d, s in previos if v["id"] in s.get("videos", {})), None)
        horas_vida = max(1.0, (t_ahora - parse_iso(v["publicado"])).total_seconds() / 3600) if v["publicado"] else None
        v["vph_vida"] = round(v["vistas"] / horas_vida, 1) if horas_vida else None
        v["acelera"] = None
        if prev:
            d_prev, p = prev
            h = (t_ahora - parse_iso(p["t"])).total_seconds() / 3600
            if h >= 1:
                v["vph"] = round(max(0, v["vistas"] - p["vistas"]) / h, 1)
                v["vph_tipo"] = f"entre snapshots ({d_prev} -> hoy, {h:.0f} h)"
                ref = p.get("vph") or p.get("vph_vida")
                if ref:
                    v["acelera"] = v["vph"] > 1.25 * ref
                continue
        v["vph"] = v["vph_vida"]
        v["vph_tipo"] = "desde publicación"


# ------------------------------------------------------------ trends / suggest
def google_trends(keywords, cfg, simular, avisos):
    tc = cfg.get("trends", {})
    res = {}
    if not keywords:
        return res
    if simular:
        for kw in keywords:
            r = random.Random(kw)
            serie = [r.randint(10, 100) for _ in range(12)]
            res[kw] = _resumen_serie(serie, {"SIM": round(statistics.mean(serie), 1)})
        return res
    try:
        from pytrends.request import TrendReq
    except ImportError:
        avisos.append("Google Trends omitido: falta pytrends (pip install pytrends).")
        return res
    ancla, resto = keywords[0], keywords[1:]
    grupos = [[ancla] + resto[i:i + 4] for i in range(0, max(1, len(resto)), 4)]
    acumulado = {kw: [] for kw in keywords}
    por_geo = {kw: {} for kw in keywords}
    try:
        py = TrendReq(hl=tc.get("hl", "es-419"), tz=360, timeout=(10, 25))
    except Exception as e:
        avisos.append(f"Google Trends no disponible: {type(e).__name__}: {e}")
        return res
    for geo in tc.get("geos", ["MX"]):
        base_ancla = None
        for g in grupos:
            try:
                py.build_payload(g, timeframe=tc.get("timeframe", "today 3-m"), geo=geo, gprop="youtube")
                df = py.interest_over_time()
            except Exception as e:
                txt = f"{type(e).__name__}: {e}"
                avisos.append(f"Google Trends {geo} {g}: {txt}")
                if "429" in txt or "TooManyRequests" in txt:
                    avisos.append("Google Trends bloqueó (429): se omite el resto de Trends en esta corrida.")
                    return _cerrar_trends(acumulado, por_geo)
                continue
            finally:
                time.sleep(float(tc.get("pausa_seg", 4)))
            if df is None or df.empty:
                continue
            m_ancla = float(df[ancla].mean()) if ancla in df else 0
            if base_ancla is None:
                base_ancla = m_ancla
            factor = (base_ancla / m_ancla) if m_ancla and base_ancla else 1.0
            for kw in g:
                if kw in df and (kw != ancla or g is grupos[0]):
                    serie = [float(x) * factor for x in df[kw].tolist()]
                    acumulado[kw].append(serie)
                    por_geo[kw][geo] = round(statistics.mean(serie), 1)
    return _cerrar_trends(acumulado, por_geo)


def _resumen_serie(serie, por_geo):
    n = max(1, len(serie) // 4)
    reciente, antes = statistics.mean(serie[-n:]), statistics.mean(serie[:-n] or serie)
    cambio = (reciente - antes) / antes if antes else 0
    return {"tendencia": round(statistics.mean(serie), 1), "reciente": round(reciente, 1),
            "direccion": "sube" if cambio > 0.15 else "baja" if cambio < -0.15 else "estable",
            "cambio_pct": round(cambio * 100), "por_geo": por_geo, "tendencia_relativa": True}


def _cerrar_trends(acumulado, por_geo):
    res = {}
    for kw, series in acumulado.items():
        if series:
            largo = min(len(s) for s in series)
            media = [statistics.mean(s[i] for s in series) for i in range(largo)]
            res[kw] = _resumen_serie(media, por_geo[kw])
    return res


def autocompletar(keywords, cfg, simular, avisos):
    ac = cfg.get("autocompletado", {})
    res = {}
    if simular:
        return {kw: [f"{kw} {s}" for s in ("frases", "explicado", "señales", "cómo")] for kw in keywords}
    import requests
    for kw in keywords:
        vistas = []
        for suf in ac.get("sufijos", [""]):
            q = (kw + suf).strip()
            try:
                r = requests.get("https://suggestqueries.google.com/complete/search", timeout=15,
                                 params={"client": "firefox", "ds": "yt", "q": q,
                                         "hl": ac.get("hl", "es"), "gl": ac.get("gl", "MX")})
                r.raise_for_status()
                try:
                    datos = json.loads(r.content.decode("utf-8"))
                except UnicodeDecodeError:
                    datos = json.loads(r.content.decode("latin-1"))
                for s in datos[1]:
                    if s not in vistas and normal(s) != normal(kw):
                        vistas.append(s)
            except Exception as e:
                avisos.append(f"Autocompletado '{q}': {type(e).__name__}: {e}")
                if "429" in str(e):
                    return res
            time.sleep(0.4)
        res[kw] = vistas[:20]
    return res


# --------------------------------------------------------------- candidatos
def evidencia(v):
    return {k: v.get(k) for k in ("titulo", "canal", "vistas", "multiplicador", "url", "formato",
                                  "publicado", "subs", "mediana_canal", "vph", "vph_tipo", "acelera")}


def construir_candidatos(videos, cfg, total_kw, trends, sugs, info, simular):
    umbral = float(cfg.get("umbral_multiplicador", 3))
    outl = [v for v in videos.values() if (v.get("multiplicador") or 0) >= umbral]
    temas = []
    for kw in cfg.get("keywords", []):
        ev = sorted((v for v in outl if kw in v.get("keywords", [])), key=lambda v: -(v["multiplicador"] or 0))
        k = {"kw": kw, "volumen": None, "competencia": None, "resultados_youtube": total_kw.get(kw)}
        if kw in trends:
            k.update(trends[kw])
        else:
            k["tendencia"] = None
            k["tendencia_relativa"] = True
        hechos = []
        if ev:
            n_sh = sum(v["formato"] == "short" for v in ev)
            hechos.append(f"{len(ev)} outliers >= {umbral:g}x en {len(set(v['canal'] for v in ev))} canales "
                          f"({n_sh} Shorts, {len(ev) - n_sh} largos); máx {ev[0]['multiplicador']}x "
                          f"«{ev[0]['titulo']}» ({ev[0]['vistas']} vistas).")
            acel = [v for v in ev if v.get("acelera")]
            if acel:
                hechos.append(f"{len(acel)} acelerando.")
        else:
            hechos.append(f"Sin outliers >= {umbral:g}x en los últimos {cfg.get('dias', 30)} días.")
        if kw in trends:
            hechos.append(f"Trends YouTube: {trends[kw]['tendencia']} relativo, {trends[kw]['direccion']} "
                          f"({trends[kw]['cambio_pct']:+d}%).")
        temas.append({"tema": kw, "angulo": "", "titulo_gancho": "", "miniatura_texto": "",
                      "por_que": " ".join(hechos), "shorts": [],
                      "evidencia": [evidencia(v) for v in ev[:6]],
                      "keywords": [k], "autocompletado": sugs.get(kw, []),
                      "riesgos": "", "puntuacion": None})
    temas.sort(key=lambda t: -max([e["multiplicador"] or 0 for e in t["evidencia"]] or [0]))
    sin_kw = sorted((v for v in outl if not v.get("keywords")), key=lambda v: -v["multiplicador"])
    top = lambda fmt: [evidencia(v) for v in sorted((v for v in outl if v["formato"] == fmt),
                                                     key=lambda v: -v["multiplicador"])[:15]]
    acel = sorted((v for v in videos.values() if v.get("acelera")), key=lambda v: -(v.get("vph") or 0))
    return {
        "generado": iso(ahora()), "simulado": simular,
        "fuente": "investigar.py: YouTube Data API v3 + Google Trends (gprop=youtube) + autocompletado YouTube",
        "nota": ("BORRADOR. tema/angulo/titulo_gancho/miniatura_texto/shorts/riesgos/puntuacion los decide "
                 "Claude o el usuario antes de copiar a temas.json. 'volumen' y 'competencia' no existen sin vidIQ: "
                 "'tendencia' es RELATIVA (Google Trends 0-100, normalizada contra la primera keyword) y "
                 "'resultados_youtube' es el totalResults aproximado de search.list."
                 + (" DATOS SIMULADOS: no usar." if simular else "")),
        "resumen": (f"{len(videos)} vídeos en español de los últimos {cfg.get('dias', 30)} días; "
                    f"{len(outl)} outliers >= {umbral:g}x ({sum(v['formato'] == 'short' for v in outl)} Shorts); "
                    f"{len(acel)} acelerando."),
        "temas": temas,
        "outliers_largos": top("largo"),
        "outliers_shorts": top("short"),
        "outliers_sin_keyword": [evidencia(v) for v in sin_kw[:15]],
        "acelerando": [evidencia(v) for v in acel[:15]],
        "investigacion": info,
    }


def imprimir(c, cuota, avisos, rutas):
    print("\n=== Investigación", "(SIMULADA)" if c["simulado"] else "", "===")
    print(c["resumen"])
    for nombre, clave in (("Largos", "outliers_largos"), ("Shorts", "outliers_shorts")):
        print(f"\nTop {nombre}:")
        for e in c[clave][:8]:
            flecha = " ↑acelera" if e.get("acelera") else ""
            print(f"  {e['multiplicador']:>6}x  {e['vistas']:>9,} v  {e.get('vph') or 0:>8,.0f} v/h{flecha}  "
                  f"{e['titulo'][:60]} — {e['canal']}")
        if not c[clave]:
            print("  (ninguno)")
    print("\nKeywords (tendencia RELATIVA):")
    for t in c["temas"]:
        k = t["keywords"][0]
        tend = f"{k['tendencia']} {k.get('direccion', '')}" if k.get("tendencia") is not None else "sin dato"
        print(f"  {t['tema'][:32]:<32} outliers {len(t['evidencia']):>2}  trends {tend:<14} "
              f"autocompl.: {', '.join(t['autocompletado'][:3])[:70]}")
    print(f"\nCuota API: {cuota['gastadas_esta_corrida']} u. esta corrida (presupuesto {cuota['presupuesto']}), "
          f"{cuota['gastadas_hoy_total']}/{cuota['cuota_diaria']} hoy; caché: {cuota['llamadas_cache']} respuestas.")
    if avisos:
        print("\nAvisos:")
        for a in avisos:
            print("  -", a)
    for r in rutas:
        print("Escrito:", r)


# ------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description="Investigación de temas gratis (YouTube API + Trends + autocompletado).")
    ap.add_argument("--fecha", default=dt.date.today().isoformat())
    ap.add_argument("--config", default=CONFIG_DEF)
    ap.add_argument("--presupuesto", type=int)
    ap.add_argument("--dias", type=int)
    ap.add_argument("--simular", action="store_true", help="sin red ni clave; datos falsos marcados SIMULADO")
    ap.add_argument("--sin-trends", action="store_true")
    ap.add_argument("--sin-autocompletar", action="store_true")
    ap.add_argument("--sin-cache", action="store_true")
    a = ap.parse_args(argv)

    cfg = leer_json(a.config)
    if not cfg:
        sys.exit(f"ERROR: no se pudo leer la config {a.config}")
    if a.dias:
        cfg["dias"] = a.dias
    presupuesto = a.presupuesto or int(cfg.get("presupuesto_unidades", 2500))
    base = os.path.join(OUT, "_investigacion", "_simulado") if a.simular else os.path.join(OUT, "_investigacion")
    avisos = []

    if a.simular:
        yt = YouTubeSimulado(base, presupuesto, cfg.get("cache_horas", {}), usar_cache=not a.sin_cache, fecha=a.fecha)
    else:
        try:
            from dotenv import load_dotenv
            load_dotenv(os.path.join(ROOT, ".env"))
        except ImportError:
            pass
        clave = os.environ.get("YOUTUBE_API_KEY", "").strip()
        cred = None
        if not clave:  # sin clave de API: usar el token OAuth del canal que ya autoriza publicar.py
            import publicar
            cred = publicar.credenciales(interactivo=False)
        yt = YouTube(clave, base, presupuesto, cfg.get("cache_horas", {}), usar_cache=not a.sin_cache, cred=cred)

    t0 = ahora()
    previos = snapshots_previos(base, a.fecha)
    videos, total_kw, descartados = investigar_youtube(yt, cfg, a.fecha, previos, avisos)
    calcular_velocidad(videos, previos, t0)

    kws = cfg.get("keywords", [])
    trends = {} if a.sin_trends or not cfg.get("trends", {}).get("activo", True) else google_trends(kws, cfg, a.simular, avisos)
    sugs = {} if a.sin_autocompletar or not cfg.get("autocompletado", {}).get("activo", True) else autocompletar(kws, cfg, a.simular, avisos)

    cuota = yt.resumen()
    snap = {"fecha": a.fecha, "t": iso(t0), "simulado": a.simular, "dias": cfg.get("dias", 30),
            "descartados": descartados, "cuota": cuota, "trends": trends, "autocompletado": sugs,
            "keywords_resultados": total_kw,
            "videos": {vid: dict(v, t=iso(t0)) for vid, v in videos.items()}}
    ruta_snap = os.path.join(base, a.fecha, "snapshot.json")
    escribir_json(ruta_snap, snap)

    info = {"snapshot": os.path.relpath(ruta_snap, ROOT), "snapshot_previo": previos[0][0] if previos else None,
            "descartados": descartados, "cuota": cuota, "avisos": avisos}
    cand = construir_candidatos(videos, cfg, total_kw, trends, sugs, info, a.simular)
    nombre = "candidatos.simulado.json" if a.simular else "candidatos.json"
    ruta_c = os.path.join(OUT, "_temas", a.fecha, nombre)
    escribir_json(ruta_c, cand)
    imprimir(cand, cuota, avisos, [ruta_snap, ruta_c])
    return 0


if __name__ == "__main__":
    sys.exit(main())
