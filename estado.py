"""Panel único de La Mente Observadora: escribe canales/ESTADO.md a partir de lo que hay en disco.

Lo ejecutan el piloto (lunes y jueves) y la tarea de Studio (diaria) al terminar, y Claude cuando
el usuario pregunta "¿cómo va?". No usa la API ni la red: lee output/*/ y canales/reportes/.

Uso: python estado.py
"""
import datetime as dt
import glob
import json
import os

RAIZ = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(RAIZ, "canales", "ESTADO.md")
# Pasos de Studio que cada producción debe tener hechos cuando la pieza ya es pública
PASOS_LARGO = ["largo_ab", "largo_pantalla_final", "largo_comentario"]
# Solo producciones del sistema actual de La Mente Observadora (las de noviembre en inglés son de Watchful, en pausa)
DESDE = "2026-12-01"


def leer(ruta, defecto=None):
    try:
        return json.load(open(ruta, encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def fecha(iso):
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")) if iso else None


def main():
    ahora = dt.datetime.now(dt.timezone.utc)
    pendientes, proximos, producciones = [], [], []

    alerta = leer(os.path.join(RAIZ, "canales", "reportes", "ALERTA.json"))
    if alerta:
        pendientes.append(f"🔴 **ALERTA de acceso a YouTube:** {alerta.get('detalle', alerta)}")

    for carpeta in sorted(glob.glob(os.path.join(RAIZ, "output", "20*_*")), reverse=True)[:8]:
        nombre = os.path.basename(carpeta)
        if nombre[:10] < DESDE:
            continue
        pq = leer(os.path.join(carpeta, "copy", "paquete.json"), {})
        pub = leer(os.path.join(carpeta, "publicado.json"), {})
        studio = leer(os.path.join(carpeta, "studio_manual.json"), {})
        verif = leer(os.path.join(carpeta, "verificacion_miniaturas.json"))
        if not pq:
            producciones.append(f"| {nombre} | sin paquete (en producción o incompleta) | — | — |")
            continue
        piezas = [k for k in pq if isinstance(pq[k], dict)]
        subidas = [k for k in piezas if k in pub]
        faltan = [k for k in piezas if k not in pub]
        publicas = [k for k in subidas if pq[k].get("programar") and fecha(pq[k]["programar"]) <= ahora]
        if faltan:
            pendientes.append(f"🟠 **{nombre}:** sin subir {', '.join(faltan)}")
        if subidas and verif is None:
            pendientes.append(f"🟠 **{nombre}:** miniaturas sin verificar (`python publicar.py output/{nombre} --verificar --corregir`)")
        elif verif and not verif.get("ok"):
            pendientes.append(f"🔴 **{nombre}:** miniaturas mal en {', '.join(verif.get('mal', []))}")
        if "largo" in subidas:
            for paso in PASOS_LARGO:
                if paso == "largo_comentario" and "largo" not in publicas:
                    continue
                if not studio.get(paso):
                    pendientes.append(f"🟠 **{nombre}:** Studio pendiente `{paso}`")
        for k in publicas:
            if k.startswith("S") and not studio.get(f"{k}_comentario") and (ahora - fecha(pq[k]["programar"])).days < 7:
                pendientes.append(f"🟡 **{nombre}:** comentario fijado pendiente en {k}")
        for k in subidas:
            f = fecha(pq[k].get("programar"))
            if f and f > ahora:
                proximos.append((f, nombre, k, pq[k].get("titulo", "")[:70].replace("|", "/")))
        verif_txt = "—" if verif is None else ("OK" if verif.get("ok") else "MAL")
        producciones.append(f"| {nombre} | {len(subidas)}/{len(piezas)} subidas, {len(publicas)} públicas | {verif_txt} | "
                            f"{sum(1 for v in studio.values() if v)} pasos |")

    informes = sorted(glob.glob(os.path.join(RAIZ, "canales", "reportes", "20*_la_mente_observadora.md")))
    ultimo = os.path.basename(informes[-1])[:10] if informes else "ninguno"

    proximos.sort()
    if proximos:
        ultimo_hueco = proximos[-1][0]
        if (ultimo_hueco - ahora).days < 2:
            pendientes.append(f"🟠 **Calendario:** lo programado se acaba el {ultimo_hueco:%d-%m %H:%M}Z; falta una producción nueva")
    else:
        pendientes.append("🔴 **Calendario vacío:** no hay nada programado")

    lineas = [
        "# La Mente Observadora — ESTADO",
        f"Generado {dt.datetime.now():%Y-%m-%d %H:%M} (hora local) por `python estado.py`. "
        "No editar a mano: se rehace desde output/ y canales/reportes/.",
        "",
        "## Pendiente",
        *(f"- {p}" for p in pendientes),
        *([] if pendientes else ["- Nada. Todo al día ✅"]),
        "",
        f"## Próximas salidas ({len(proximos)} programadas)",
        "| Fecha (UTC) | Producción | Pieza | Título |",
        "|---|---|---|---|",
        *(f"| {f:%a %d-%m %H:%M} | {n[:28]} | {k} | {t} |" for f, n, k, t in proximos[:20]),
        "",
        "## Producciones recientes",
        "| Carpeta | Subidas | Miniaturas | Studio |",
        "|---|---|---|---|",
        *producciones,
        "",
        "## Automatización",
        "- **Piloto:** lunes y jueves a las 09:00 (produce 1 largo + 7 Shorts y los programa).",
        "- **Studio:** a diario a las 18:25 (A/B, pantalla final, comentarios fijados, verificación de miniaturas).",
        "- **Informe:** Windows, lunes a las 08:00.",
        f"- **Último informe:** {ultimo} → `canales/reportes/`.",
    ]
    open(SALIDA, "w", encoding="utf-8").write("\n".join(lineas) + "\n")
    print(f"{SALIDA}: {len(pendientes)} pendientes, {len(proximos)} programadas")


if __name__ == "__main__":
    main()
