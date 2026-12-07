"""Imágenes hero con ARTE REAL de dominio público / licencia libre (Wikimedia Commons). Gratis, sin IA.

Cada escena hero de guion.json lleva "arte": "<búsqueda en inglés>" (p. ej. "Seneca bust",
"Machiavelli portrait Santi di Tito", "Death of Seneca painting"). Si una escena no tiene "arte",
se reporta para generarla con generar_imagenes.py (Z-Image local).

Uso:
  python buscar_arte.py output/<carpeta> [--ids L01,S1_01] [--prueba] [--sobrescribir]
--prueba: muestra los candidatos (título, licencia, tamaño) sin descargar.
Elige entre los 3 resultados más relevantes y aplica el etalonaje oscuro del canal (--sin-grado lo quita).
Salida: imagenes/<ID>.png (1920x1080 o 1080x1920), imagenes/creditos.json y copy/creditos.md.
"""
import argparse, html, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "VidStudioArt/1.0 (educational video tool)"}
LICENCIAS_OK = ("public domain", "pd", "cc0", "cc by", "cc-by")   # CC BY y CC BY-SA exigen crédito
TAM = {"16:9": (1920, 1080), "9:16": (1080, 1920)}
MIN_LADO = 900


def abrir(req, timeout, intentos=4):
    """urlopen que, ante un 429 de Wikimedia, espera lo que pide Retry-After (60 s si no lo dice)."""
    for i in range(intentos):
        try:
            return urllib.request.urlopen(req, timeout=timeout)
        except urllib.error.HTTPError as ex:
            if ex.code != 429 or i == intentos - 1:
                raise
            ra = ex.headers.get("Retry-After", "")
            espera = int(ra) + 1 if ra.isdigit() else 60
            print(f"[429] Wikimedia pide esperar {espera} s", flush=True)
            time.sleep(espera)


def buscar(consulta, n=12):
    q = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": n,
         "gsrsearch": f"{consulta} filetype:bitmap", "prop": "imageinfo", "iiurlwidth": 2400,
         "iiprop": "url|size|extmetadata", "iiextmetadatafilter": "LicenseShortName|Artist"}
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode(q), headers=UA)
    d = json.load(abrir(req, 30))
    out = []
    for p in sorted(d.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99)):
        ii = p["imageinfo"][0]
        m = ii.get("extmetadata", {})
        lic = m.get("LicenseShortName", {}).get("value", "")
        if not lic.lower().startswith(LICENCIAS_OK) or min(ii["width"], ii["height"]) < MIN_LADO:
            continue
        autor = html.unescape(re.sub(r"<[^>]+>", "", m.get("Artist", {}).get("value", ""))).strip() or "Desconocido"
        out.append({"titulo": p["title"], "licencia": lic, "autor": autor[:120], "ancho": ii["width"],
                    "alto": ii["height"], "url": ii.get("thumburl") or ii["url"], "pagina": ii["descriptionurl"]})
    return out


def elegir(cands, fmt, usados):
    """Manda la relevancia de la búsqueda: entre los 3 primeros no usados, el de proporción más cercana al formato."""
    w, h = TAM[fmt]
    libres = [c for c in cands if c["titulo"] not in usados][:3]
    return min(libres, key=lambda c: abs(c["ancho"] / c["alto"] - w / h), default=None)


# Etalonaje del canal: desatura, oscurece, empuja a azul frío y viñetea, para que foto, cuadro y grabado
# se vean como una sola pieza (paleta #0B0C10 / #66FCF1 / #E5C158).
GRADO = "eq=saturation=0.45:contrast=1.18:brightness=-0.06,colorbalance=bs=0.08:bm=0.04:bh=-0.02,vignette=PI/4"


def descargar(c, destino, fmt, grado=True):
    w, h = TAM[fmt]
    tmp = os.path.join(tempfile.mkdtemp(), "src")
    with abrir(urllib.request.Request(c["url"], headers=UA), 60) as r, open(tmp, "wb") as f:
        f.write(r.read())
    # cubrir el cuadro; recorte centrado en horizontal y alto (25 %) en vertical, donde suelen estar las caras
    vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}:(iw-{w})/2:(ih-{h})*0.25"
    if grado:
        vf += "," + GRADO
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-vf", vf, "-frames:v", "1", destino], check=True)


def escenas(carpeta):
    g = json.load(open(os.path.join(carpeta, "guion", "guion.json"), encoding="utf-8"))
    out = [(e, "16:9") for e in g.get("largo", {}).get("escenas", [])]
    for s in g.get("shorts", []):
        out += [(e, "9:16") for e in s.get("escenas", [])]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("--ids", default="")
    ap.add_argument("--prueba", action="store_true")
    ap.add_argument("--sobrescribir", action="store_true")
    ap.add_argument("--sin-grado", action="store_true", help="no aplicar el etalonaje oscuro del canal")
    a = ap.parse_args()
    carpeta = a.carpeta if os.path.isdir(a.carpeta) else os.path.join("output", a.carpeta)
    if a.ids:
        quiero = a.ids.split(",")
    else:
        plan = os.path.join(carpeta, "guion", "scene_plan.json")
        if not os.path.exists(plan):
            sys.exit("Falta guion/scene_plan.json: ejecuta antes `python script_dna.py plan <carpeta>` o pasa --ids")
        quiero = json.load(open(plan, encoding="utf-8"))["hero_scenes"]
    por_id = {e["id"]: (e, fmt) for e, fmt in escenas(carpeta)}
    dir_img = os.path.join(carpeta, "imagenes")
    os.makedirs(dir_img, exist_ok=True)
    ruta_cred = os.path.join(dir_img, "creditos.json")
    creditos = json.load(open(ruta_cred, encoding="utf-8")) if os.path.exists(ruta_cred) else {}
    usados = {c["titulo"] for c in creditos.values()}
    sin_arte, fallos = [], []
    for eid in quiero:
        if eid not in por_id:
            fallos.append(f"{eid}: no está en guion.json")
            continue
        e, fmt = por_id[eid]
        destino = os.path.join(dir_img, eid + ".png")
        if os.path.exists(destino) and not a.sobrescribir and not a.prueba:
            print(f"[SKIP] {eid} ya existe")
            continue
        if not e.get("arte"):
            sin_arte.append(eid)
            continue
        cands = buscar(e["arte"])
        if a.prueba:
            print(f"\n{eid} ({fmt}) arte='{e['arte']}': {len(cands)} candidatos válidos")
            for c in cands[:5]:
                print(f"   {c['titulo'][:70]} | {c['licencia']} | {c['ancho']}x{c['alto']}")
            continue
        c = elegir(cands, fmt, usados)
        if not c:
            fallos.append(f"{eid}: sin resultados libres para '{e['arte']}' (cambiar 'arte' o usar generar_imagenes.py)")
            continue
        descargar(c, destino, fmt, grado=not a.sin_grado)
        usados.add(c["titulo"])
        creditos[eid] = c
        with open(ruta_cred, "w", encoding="utf-8") as f:   # tras cada imagen: si algo falla, el crédito no se pierde
            json.dump(creditos, f, ensure_ascii=False, indent=2)
        time.sleep(2)
        print(f"[OK] {eid} <- {c['titulo']} ({c['licencia']})", flush=True)
    if not a.prueba:
        json.dump(creditos, open(ruta_cred, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        os.makedirs(os.path.join(carpeta, "copy"), exist_ok=True)
        lineas = sorted({f"- {c['titulo'][5:].rsplit('.', 1)[0]}: {c['autor']} ({c['licencia']}), Wikimedia Commons"
                         for c in creditos.values()})
        with open(os.path.join(carpeta, "copy", "creditos.md"), "w", encoding="utf-8") as f:
            f.write("Imágenes:\n" + "\n".join(lineas) + "\n")
    if sin_arte:
        print("SIN 'arte' (generar con generar_imagenes.py --ids):", ",".join(sin_arte))
    for x in fallos:
        print("FALLO:", x)
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
