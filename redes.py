"""Publica Shorts/Reels de una producción en redes (por marca). Simulacro por defecto.

Uso:
  python redes.py output/<produccion> --marca la_mente_observadora --plataforma instagram
  python redes.py output/<produccion> --marca la_mente_observadora --plataforma instagram --pieza S1 \
      --url-base https://TU-URL-PUBLICA --subir

Instagram exige que el video esté en una URL pública: --url-base es la raíz pública de la CARPETA de la
producción (p. ej. un túnel Cloudflare apuntando a `python -m http.server` dentro de esa carpeta).
Credenciales (NO están en el repo): ~/.vidstudio/redes/<marca>.<plataforma>.json
  instagram: {"token": "...", "ig_user_id": "..."}
Antes de publicar se verifica que la cuenta autorizada sea la esperada en redes.json.
"""
import argparse, json, os, sys, time, urllib.parse, urllib.request

RAIZ = os.path.dirname(os.path.abspath(__file__))
CRED = os.path.join(os.path.expanduser("~"), ".vidstudio", "redes")
API = "https://graph.instagram.com/v23.0"


def http(metodo, url, datos=None, token=None):
    h = {"Authorization": f"Bearer {token}"} if token else {}
    cuerpo = None
    if datos is not None:
        cuerpo = urllib.parse.urlencode(datos).encode()
    req = urllib.request.Request(url, data=cuerpo, headers=h, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"Error {e.code} de la API: {e.read().decode()[:400]}")


def texto(p):
    tags = " ".join(p.get("hashtags", [])) if isinstance(p.get("hashtags"), list) else ""
    desc = p.get("descripcion", "")
    return (p["titulo"] + "\n\n" + desc + ("\n\n" + tags if tags else ""))[:2200]


def instagram(marca, cfg, p, carpeta, url_base, subir):
    ruta = os.path.join(carpeta, p["video"])
    url = url_base.rstrip("/") + "/" + p["video"].replace("\\", "/") if url_base else None
    print(f"  video: {ruta} ({os.path.getsize(ruta)/1e6:.0f} MB)\n  url pública: {url or '(falta --url-base)'}")
    print("  texto:", texto(p)[:120].replace("\n", " "), "...")
    if not subir:
        return None
    cred_f = os.path.join(CRED, f"{marca}.instagram.json")
    if not os.path.exists(cred_f):
        sys.exit(f"Falta {cred_f} con token e ig_user_id (configúralo tú).")
    cred = json.load(open(cred_f))
    if not url:
        sys.exit("Falta --url-base (Instagram necesita el video en una URL pública).")
    # Verificar cuenta
    yo = http("GET", f"{API}/me?fields=username,user_id", token=cred["token"])
    esperado = cfg["handle"].lower()
    if (yo.get("username") or "").lower() != esperado:
        sys.exit(f"Cuenta equivocada: autorizada @{yo.get('username')}, esperada @{esperado}. No se publica.")
    cont = http("POST", f"{API}/{cred['ig_user_id']}/media",
                {"media_type": "REELS", "video_url": url, "caption": texto(p), "share_to_feed": "true"}, cred["token"])
    cid = cont["id"]
    for _ in range(60):  # espera a que Instagram procese el video
        st = http("GET", f"{API}/{cid}?fields=status_code,status", token=cred["token"])
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            sys.exit(f"Instagram rechazó el video: {st}")
        time.sleep(5)
    else:
        sys.exit("Tiempo agotado procesando el video en Instagram.")
    pub = http("POST", f"{API}/{cred['ig_user_id']}/media_publish", {"creation_id": cid}, cred["token"])
    return pub["id"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("--marca", required=True)
    ap.add_argument("--plataforma", required=True, choices=["instagram"])  # facebook/tiktok: pendientes
    ap.add_argument("--pieza")
    ap.add_argument("--url-base")
    ap.add_argument("--subir", action="store_true")
    a = ap.parse_args()
    redes = json.load(open(os.path.join(RAIZ, "redes.json"), encoding="utf-8"))
    cfg = redes.get(a.marca, {}).get(a.plataforma)
    if not cfg:
        sys.exit(f"{a.marca}/{a.plataforma} no está en redes.json")
    pq = json.load(open(os.path.join(a.carpeta, "copy", "paquete.json"), encoding="utf-8"))
    reg_f = os.path.join(a.carpeta, "publicado_redes.json")
    hecho = json.load(open(reg_f)) if os.path.exists(reg_f) else {}
    for k, p in pq.items():
        if p.get("formato") != "9:16" or (a.pieza and k != a.pieza):
            continue  # Reels = solo verticales
        clave = f"{a.marca}.{a.plataforma}.{k}"
        print(f"{k}: {p['titulo']}")
        if clave in hecho:
            print("  ya publicado:", hecho[clave]); continue
        r = instagram(a.marca, cfg, p, a.carpeta, a.url_base, a.subir)
        if r:
            hecho[clave] = r
            json.dump(hecho, open(reg_f, "w"), indent=1)
            print("  OK", r)
    if not a.subir:
        print("\n(simulacro; añade --subir para publicar)")


if __name__ == "__main__":
    main()
