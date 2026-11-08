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
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube"]


def servicio():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    cred = Credentials.from_authorized_user_file(TOKEN, SCOPES) if os.path.exists(TOKEN) else None
    if not cred or not cred.valid:
        if cred and cred.expired and cred.refresh_token:
            cred.refresh(Request())
        else:
            if not os.path.exists(SECRET):
                sys.exit(f"Falta {SECRET}. Créalo en Google Cloud (OAuth, app de escritorio) y colócalo ahí.")
            cred = InstalledAppFlow.from_client_secrets_file(SECRET, SCOPES).run_local_server(port=0, prompt='consent select_account')
        with open(TOKEN, "w") as f:
            f.write(cred.to_json())
    return build("youtube", "v3", credentials=cred)


def cuerpo(p, programar):
    desc = p["descripcion"]
    status = {"privacyStatus": "private", "selfDeclaredMadeForKids": False,
              "containsSyntheticMedia": bool(p.get("contenido_sintetico", True))}
    if programar and p.get("formato") == "16:9":
        status["publishAt"] = programar  # YouTube exige privado + publishAt
    return {"snippet": {"title": p["titulo"][:100], "description": desc, "tags": p.get("tags", []),
                        "categoryId": "27", "defaultLanguage": "es", "defaultAudioLanguage": "es"},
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
        sn["description"] = f"▶ Análisis completo: {largo}\n\n" + sn["description"]
        yt.videos().update(part="snippet", body={"id": vid, "snippet": {
            "title": sn["title"], "description": sn["description"], "categoryId": sn["categoryId"],
            "tags": sn.get("tags", []), "defaultLanguage": sn.get("defaultLanguage", "es")}}).execute()
        print(" ", k, "descripción con link al largo")
    reg = os.path.join(carpeta, "playlist.json")
    if os.path.exists(reg):
        pid = json.load(open(reg))["id"]
    else:
        pl = yt.playlists().insert(part="snippet,status", body={
            "snippet": {"title": pq["largo"]["titulo"][:150], "description": "Largo y Shorts de la serie.", "defaultLanguage": "es"},
            "status": {"privacyStatus": "public"}}).execute()
        pid = pl["id"]
        json.dump({"id": pid, "url": f"https://www.youtube.com/playlist?list={pid}"}, open(reg, "w"))
    ya = {i["snippet"]["resourceId"]["videoId"] for i in
          yt.playlistItems().list(part="snippet", playlistId=pid, maxResults=50).execute().get("items", [])}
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
    ap.add_argument("--canal", default="UCXGyhNMxudnwj8-po90wldg")  # La Mente Observadora
    a = ap.parse_args()
    pq = json.load(open(os.path.join(a.carpeta, "copy", "paquete.json"), encoding="utf-8"))
    piezas = [k for k in pq if not a.pieza or k == a.pieza]
    yt = servicio() if (a.subir or a.enlazar) else None
    if yt:
        ids = [c["id"] for c in yt.channels().list(part="id", mine=True).execute()["items"]]
        if a.canal not in ids:
            sys.exit(f"Canal equivocado: autorizado {ids}, esperado {a.canal}. Borra ~/.vidstudio/token.json y elige el canal correcto.")
    reg = os.path.join(a.carpeta, "publicado.json")
    hecho = json.load(open(reg)) if os.path.exists(reg) else {}
    if a.enlazar:
        enlazar(yt or servicio(), a.carpeta, pq, hecho)
        return
    for k in piezas:
        p = pq[k]
        ruta = os.path.join(a.carpeta, p["video"])
        print(f"{k}: {p['titulo']}  [{p['formato']}, privado]  {os.path.getsize(ruta)/1e6:.0f} MB")
        if not a.subir:
            continue
        if k in hecho:
            print("  ya subido:", hecho[k]); continue
        from googleapiclient.http import MediaFileUpload
        req = yt.videos().insert(part="snippet,status", body=cuerpo(p, a.programar),
                                 media_body=MediaFileUpload(ruta, chunksize=8 * 1024 * 1024, resumable=True))
        resp = None
        while resp is None:
            st, resp = req.next_chunk()
            if st:
                print(f"  {int(st.progress() * 100)}%")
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
