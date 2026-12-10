"""comentarios.py: lo que pide el público en los comentarios de los outliers del nicho.

Lee los outliers que dejó investigar.py (output/_temas/<fecha>/candidatos.json), baja los
comentarios top de cada uno con yt-dlp (sin cuenta ni cuota) y separa:
  - preguntas ("¿...?", "cómo...", "qué hago si...")    -> temas y ganchos ya pedidos
  - peticiones ("haz un video", "habla de", "parte 2")  -> temas que el público quiere
  - frases que más se repiten (2-3 palabras)            -> palabras del público para títulos
Escribe output/_temas/<fecha>/comentarios.md y comentarios.json. No responde ni publica nada.

Uso: python comentarios.py [--fecha AAAA-MM-DD] [--videos 12] [--por-video 100]
No usa credenciales: yt-dlp lee la página pública.
"""
import argparse
import collections
import datetime as dt
import json
import os
import re
import sys
import unicodedata

RAIZ = os.path.dirname(os.path.abspath(__file__))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PREGUNTA = re.compile(r"[¿?]|^(c[oó]mo|qu[eé] hago|por qu[eé]|qu[eé] pasa|es normal|alguien sabe)\b", re.I)
PETICION = re.compile(r"(haz|hagan|haga|podr[ií]as? hacer|hablen?|habla) (un |una |m[aá]s )?(video|parte|sobre|de)\b|"
                      r"parte 2|segunda parte|m[aá]s videos? (de|como|sobre)", re.I)
VACIAS = set("""de la que el en y a los se del las un por con no una su para es al lo como más mas pero sus le ya o
este si porque esta entre cuando muy sin sobre también me hasta hay donde quien desde todo nos durante todos uno les
ni contra otros ese eso ante ellos e esto mí antes algunos qué unos yo otro otras otra él tanto esa estos mucho
quienes nada muchos cual poco ella estar estas algunas algo nosotros mi mis tú te ti tu tus ellas nosotras vosotros
vosotras os mío mía míos mías tuyo tuya tuyos tuyas suyo suya suyos suyas nuestro nuestra nuestros nuestras vuestro
vuestra vuestros vuestras esos esas estoy estás está estamos estáis están ser es soy eres son fue era video gracias
muy bien excelente buen bueno saludos q k d x pq jaja""".split())


def normal(t):
    t = unicodedata.normalize("NFKC", t)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)).strip()


def comentarios_de(url, n):
    """Comentarios top vía yt-dlp (sin cuenta: la API exige el permiso youtube.force-ssl, que el token no tiene)."""
    import yt_dlp
    o = {"skip_download": True, "getcomments": True, "quiet": True, "no_warnings": True,
         "extractor_args": {"youtube": {"max_comments": [str(n), "all", "0"], "comment_sort": ["top"]}}}
    try:
        info = yt_dlp.YoutubeDL(o).extract_info(url, download=False)
    except Exception as e:
        print(f"  {url}: sin comentarios ({str(e)[:80]})")
        return []
    return [{"texto": normal(c.get("text", "")), "likes": c.get("like_count") or 0,
             "respuestas": 0 if c.get("parent", "root") == "root" else 0}
            for c in (info.get("comments") or []) if c.get("parent", "root") == "root"]


def frases(textos):
    c = collections.Counter()
    for t in textos:
        w = [x for x in re.findall(r"[a-záéíóúñü]+", t.lower()) if len(x) > 2]
        for k in (2, 3):
            for i in range(len(w) - k + 1):
                g = w[i:i + k]
                if g[0] in VACIAS or g[-1] in VACIAS:
                    continue
                c[" ".join(g)] += 1
    return [(f, n) for f, n in c.most_common(40) if n >= 3][:25]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fecha", default=dt.date.today().isoformat())
    ap.add_argument("--videos", type=int, default=12, help="outliers a leer (mitad largos, mitad Shorts)")
    ap.add_argument("--por-video", type=int, default=100)
    a = ap.parse_args()
    carpeta = os.path.join(RAIZ, "output", "_temas", a.fecha)
    ruta = os.path.join(carpeta, "candidatos.json")
    if not os.path.exists(ruta):
        sys.exit(f"Falta {ruta}: ejecuta antes python investigar.py")
    cand = json.load(open(ruta, encoding="utf-8"))
    mitad = max(1, a.videos // 2)
    videos = cand.get("outliers_largos", [])[:mitad] + cand.get("outliers_shorts", [])[:a.videos - mitad]

    preguntas, peticiones, todos, fuentes = [], [], [], []
    for v in videos:
        cs = comentarios_de(v["url"], a.por_video)
        fuentes.append({"titulo": v["titulo"], "url": v["url"], "vistas": v["vistas"],
                        "multiplicador": v["multiplicador"], "comentarios": len(cs)})
        print(f"  {len(cs):3d} comentarios · {v['multiplicador']}x · {v['titulo'][:60]}")
        for c in cs:
            c["video"] = v["titulo"][:60]
            todos.append(c["texto"])
            if PETICION.search(c["texto"]):
                peticiones.append(c)
            elif PREGUNTA.search(c["texto"]) and len(c["texto"]) < 300:
                preguntas.append(c)
    peso = lambda c: c["likes"] + 3 * c["respuestas"]
    preguntas.sort(key=peso, reverse=True)
    peticiones.sort(key=peso, reverse=True)
    top = frases(todos)

    res = {"fecha": a.fecha, "fuentes": fuentes, "total": len(todos), "preguntas": preguntas[:40],
           "peticiones": peticiones[:30], "frases": top}
    json.dump(res, open(os.path.join(carpeta, "comentarios.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    L = [f"# Lo que pide el público — {a.fecha}", f"{len(todos)} comentarios de {len(fuentes)} outliers del nicho "
         "(orden: likes). Usar como evidencia de tema/gancho; citar el video fuente.", "",
         "## Peticiones de temas"]
    L += [f"- ({c['likes']}👍) {c['texto'][:220]} — *{c['video']}*" for c in peticiones[:20]] or ["- (ninguna)"]
    L += ["", "## Preguntas"]
    L += [f"- ({c['likes']}👍) {c['texto'][:220]} — *{c['video']}*" for c in preguntas[:30]] or ["- (ninguna)"]
    L += ["", "## Palabras del público (para títulos)", ", ".join(f"{f} ({n})" for f, n in top) or "(sin repeticiones)",
          "", "## Fuentes"] + [f"- {f['multiplicador']}x · {f['vistas']:,} v · [{f['titulo'][:70]}]({f['url']})" for f in fuentes]
    md = os.path.join(carpeta, "comentarios.md")
    open(md, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(f"{md}: {len(peticiones)} peticiones, {len(preguntas)} preguntas, {len(top)} frases")


if __name__ == "__main__":
    main()
