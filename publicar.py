"""Publica una producción de VidStudio en YouTube (YouTube Data API v3) como PRIVADO.

Uso:
  python publicar.py output/<produccion>                 # simulacro: muestra qué subiría
  python publicar.py output/<produccion> --subir         # sube TODO como privado
  python publicar.py output/<produccion> --subir --pieza S1
  python publicar.py output/<produccion> --enlazar   # DESPUÉS de subir todo: link al largo en los Shorts + playlist
  python publicar.py output/<produccion> --subir --programar 2026-11-10T14:00:00Z   # largo programado; Shorts privados

Credenciales (NO están en el repo): coloca client_secret.json en ~/.vidstudio/
El primer --subir abre el navegador para autorizar; el token queda en ~/.vidstudio/token.json.
Nunca se publica como público desde este script.
"""
import argparse, json, os, sys

CARPETA_CRED = os.path.join(os.path.expanduser("~"), ".vidstudio")
SECRET = os.path.join(CARPETA_CRED, "client_secret.json")
TOKEN = os.path.join(CARPETA_CRED, "token.json")
IDIOMA = "es"  # main() lo pone en "en" con --perfil watchful
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube",
          "https://www.googleapis.com/auth/yt-analytics.readonly"]  # analytics: CTR, impresiones, retención (2026-12-01)


def servicio(perfil=None, interactivo=True):
    """perfil=None usa token.json (La Mente Observadora); perfil='watchful' usa token_watchful.json."""
    from googleapiclient.discovery import build
    return build("youtube", "v3", credentials=credenciales(perfil, interactivo))


def analytics(perfil=None, interactivo=True):
    """Cliente de YouTube Analytics API v2 (mismo token que servicio)."""
    from googleapiclient.discovery import build
    return build("youtubeAnalytics", "v2", credentials=credenciales(perfil, interactivo))


class TokenInvalido(Exception):
    """El token caducó o le faltan permisos y no se puede abrir el navegador (modo no interactivo)."""


def credenciales(perfil=None, interactivo=True):
    TOKEN = os.path.join(CARPETA_CRED, f"token_{perfil}.json") if perfil else globals()["TOKEN"]
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    cred = Credentials.from_authorized_user_file(TOKEN) if os.path.exists(TOKEN) else None
    if cred and not cred.has_scopes(SCOPES):  # token antiguo sin algún permiso (p. ej. analytics): reautorizar
        print("El token no tiene todos los permisos (falta analytics). Abriendo el navegador para reautorizar...")
        cred = None
    if not cred or not cred.valid:
        refrescado = False
        if cred and cred.expired and cred.refresh_token:
            try:
                cred.refresh(Request())
                refrescado = True
            except Exception as e:  # app OAuth en "Prueba": el token caduca a los 7 días (invalid_grant)
                print(f"Token caducado o revocado ({str(e)[:80]}). Abriendo el navegador para reautorizar...")
        if not refrescado:
            if not interactivo:
                raise TokenInvalido(f"Token de '{perfil or 'la_mente_observadora'}' caducado, revocado o sin permisos. "
                                    f"Reautorizar: python publicar.py x --autorizar" + (f" --perfil {perfil}" if perfil else ""))
            if not os.path.exists(SECRET):
                sys.exit(f"Falta {SECRET}. Créalo en Google Cloud (OAuth, app de escritorio) y colócalo ahí.")
            cred = InstalledAppFlow.from_client_secrets_file(SECRET, SCOPES).run_local_server(port=0, prompt='consent select_account')
        with open(TOKEN, "w") as f:
            f.write(cred.to_json())
    return cred


def cuerpo(p, programar):
    desc = p["descripcion"]
    status = {"privacyStatus": "private", "selfDeclaredMadeForKids": False,
              "containsSyntheticMedia": bool(p.get("contenido_sintetico", True))}
    prog = p.get("programar") or (programar if p.get("formato") == "16:9" else None)
    if prog:
        status["publishAt"] = prog  # YouTube exige privado + publishAt
    return {"snippet": {"title": p["titulo"][:100], "description": desc, "tags": p.get("tags", []),
                        "categoryId": "27", "defaultLanguage": IDIOMA, "defaultAudioLanguage": IDIOMA},
            "status": status}


def enlazar(yt, carpeta, pq, hecho):
    """Enlaza los Shorts con el largo: link en la descripción de cada Short + playlist con todas las piezas."""
    largo = hecho.get("largo")
    if not largo:
        sys.exit("Falta el largo en publicado.json")
    for k, url in hecho.items():
        if k == "largo":
            continue
        vid = url.rsplit("/", 1)[1]
        sn = yt.videos().list(part="snippet", id=vid).execute()["items"][0]["snippet"]
        if largo in sn["description"]:
            print(" ", k, "ya enlazado"); continue
        sn["description"] = f"▶ {'Full analysis' if IDIOMA == 'en' else 'Análisis completo'}: {largo}\n\n" + sn["description"]
        yt.videos().update(part="snippet", body={"id": vid, "snippet": {
            "title": sn["title"], "description": sn["description"], "categoryId": sn["categoryId"],
            "tags": sn.get("tags", []), "defaultLanguage": sn.get("defaultLanguage", IDIOMA)}}).execute()
        print(" ", k, "descripción con link al largo")
    reg = os.path.join(carpeta, "playlist.json")
    if os.path.exists(reg):
        pid = json.load(open(reg))["id"]
    else:
        pl = yt.playlists().insert(part="snippet,status", body={
            "snippet": {"title": pq["largo"]["titulo"][:150], "description": "Long video and Shorts of the series." if IDIOMA == "en" else "Largo y Shorts de la serie.", "defaultLanguage": IDIOMA},
            "status": {"privacyStatus": "public"}}).execute()
        pid = pl["id"]
        json.dump({"id": pid, "url": f"https://www.youtube.com/playlist?list={pid}"}, open(reg, "w"))
    ya = set()
    for _ in range(5):
        try:
            ya = {i["snippet"]["resourceId"]["videoId"] for i in
                  yt.playlistItems().list(part="snippet", playlistId=pid, maxResults=50).execute().get("items", [])}
            break
        except Exception:
            import time; time.sleep(4)
    orden = ["largo"] + [k for k in hecho if k != "largo"]
    for k in orden:
        vid = hecho[k].rsplit("/", 1)[1]
        if vid in ya:
            continue
        for intento in range(4):
            try:
                yt.playlistItems().insert(part="snippet", body={"snippet": {"playlistId": pid, "resourceId": {
                    "kind": "youtube#video", "videoId": vid}}}).execute()
                break
            except Exception as e:
                if intento == 3:
                    raise
                import time; time.sleep(3)
        print(" ", k, "en playlist")
    print("  playlist: https://www.youtube.com/playlist?list=" + pid)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("--subir", action="store_true")
    ap.add_argument("--pieza")
    ap.add_argument("--programar")
    ap.add_argument("--enlazar", action="store_true", help="link al largo en cada Short + playlist (tras subir)")
    ap.add_argument("--reprogramar", action="store_true", help="aplica a lo ya subido la fecha 'programar' de copy/paquete.json")
    ap.add_argument("--canal", default="UCXGyhNMxudnwj8-po90wldg")  # La Mente Observadora
    ap.add_argument("--perfil", help="token por canal: 'watchful' usa ~/.vidstudio/token_watchful.json")
    ap.add_argument("--autorizar", action="store_true", help="solo autoriza el perfil e imprime el canal (id y nombre)")
    a = ap.parse_args()
    global IDIOMA
    IDIOMA = "en" if a.perfil == "watchful" else "es"
    if a.autorizar:
        yt = servicio(a.perfil)
        for c in yt.channels().list(part="id,snippet", mine=True).execute()["items"]:
            print("Canal autorizado:", c["id"], "|", c["snippet"]["title"], "|", c["snippet"].get("customUrl", ""))
        return
    pq = json.load(open(os.path.join(a.carpeta, "copy", "paquete.json"), encoding="utf-8"))
    piezas = [k for k in pq if not a.pieza or k == a.pieza]
    yt = servicio(a.perfil) if (a.subir or a.enlazar or a.reprogramar) else None
    if yt:
        ids = [c["id"] for c in yt.channels().list(part="id", mine=True).execute()["items"]]
        if a.perfil and a.canal == "UCXGyhNMxudnwj8-po90wldg":
            sys.exit("Con --perfil indica también --canal <ID del canal nuevo> (usa --autorizar para verlo).")
        if a.canal not in ids:
            sys.exit(f"Canal equivocado: autorizado {ids}, esperado {a.canal}. Borra ~/.vidstudio/token.json y elige el canal correcto.")
    reg = os.path.join(a.carpeta, "publicado.json")
    hecho = json.load(open(reg)) if os.path.exists(reg) else {}
    if a.enlazar:
        enlazar(yt or servicio(a.perfil), a.carpeta, pq, hecho)
        return
    if a.reprogramar:
        # cambia la fecha de salida de piezas ya subidas (siguen privadas hasta esa hora)
        for k in piezas:
            if k not in hecho or not pq[k].get("programar"):
                continue
            vid = hecho[k].rsplit("/", 1)[1]
            st = yt.videos().list(part="status", id=vid).execute()["items"][0]["status"]
            if st.get("privacyStatus") != "private":
                print(f"  {k}: ya es {st.get('privacyStatus')}, no se toca"); continue
            body = {"privacyStatus": "private", "publishAt": pq[k]["programar"],
                    "selfDeclaredMadeForKids": st.get("selfDeclaredMadeForKids", False)}
            if "containsSyntheticMedia" in st:
                body["containsSyntheticMedia"] = st["containsSyntheticMedia"]
            yt.videos().update(part="status", body={"id": vid, "status": body}).execute()
            print(f"  {k}: {st.get('publishAt')} -> {pq[k]['programar']}")
        return
    for k in piezas:
        p = pq[k]
        if not p.get("video"):
            print(f"{k}: {p['titulo']}  [{p['formato']}]  (sin render todavía)")
            continue
        ruta = os.path.join(a.carpeta, p["video"])
        print(f"{k}: {p['titulo']}  [{p['formato']}, privado]  {os.path.getsize(ruta)/1e6:.0f} MB")
        if not a.subir:
            continue
        if k in hecho:
            print("  ya subido:", hecho[k]); continue
        from googleapiclient.http import MediaFileUpload
        from googleapiclient.errors import HttpError
        import socket, ssl, time
        req = yt.videos().insert(part="snippet,status", body=cuerpo(p, a.programar),
                                 media_body=MediaFileUpload(ruta, chunksize=4 * 1024 * 1024, resumable=True))
        resp, fallos = None, 0
        while resp is None:
            try:
                st, resp = req.next_chunk(num_retries=5)
                fallos = 0
                if st:
                    print(f"  {int(st.progress() * 100)}%", flush=True)
            except (ConnectionError, TimeoutError, socket.error, ssl.SSLError, OSError, HttpError) as e:
                if isinstance(e, HttpError) and e.resp.status not in (500, 502, 503, 504):
                    raise
                fallos += 1
                if fallos > 8:
                    raise
                espera = min(60, 2 ** fallos)
                print(f"  reintento {fallos}/8 en {espera}s ({type(e).__name__}: {str(e)[:80]})", flush=True)
                time.sleep(espera)
        vid = resp["id"]
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(os.path.join(a.carpeta, p["miniatura"]))).execute()
        except Exception as e:
            print("  miniatura no aplicada:", str(e)[:120])
        hecho[k] = f"https://youtu.be/{vid}"
        json.dump(hecho, open(reg, "w"), indent=1)
        print("  OK", hecho[k])


if __name__ == "__main__":
    main()
