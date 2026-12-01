"""Registro de aprendizaje: qué rasgos de un video se asocian con más vistas, con datos duros de YouTube.

Uso:
  python aprendizaje.py actualizar [--no-interactivo]   # registro.json + reglas.md (La Mente Observadora)

Métrica principal: VISTAS A 7 DÍAS (Analytics API, desde la publicación), para comparar videos de distinta edad.
Se compara como múltiplo de la mediana del mismo tipo (largo o Short) del canal.

Estados de una regla (rasgo):
  CONFIRMADA  ≥3 piezas con el rasgo y ≥3 sin él, y mediana con / mediana sin ≥ 1.5
  RETIRADA    estaba CONFIRMADA y ahora el cociente < 1.0
  HIPÓTESIS   el resto (poca muestra o diferencia pequeña)
Salida: canales/aprendizaje/registro.json y reglas.md
"""
import argparse, datetime as dt, glob, json, os, re, statistics, sys

import publicar

CANAL = "UCXGyhNMxudnwj8-po90wldg"
DIR = os.path.join("canales", "aprendizaje")
MIN_N, UMBRAL_OK, UMBRAL_MAL = 3, 1.5, 1.0
NOMBRES = r"maquiavel|séneca|seneca|marco aurelio|epicteto|sun tzu|nietzsche|jung|musashi"

RASGOS = {  # nombre: (descripción, función(pieza) -> bool | None)
    "nombre_propio_titulo": ("El título nombra a un pensador (Maquiavelo, Séneca, Marco Aurelio…)",
                             lambda p: bool(re.search(NOMBRES, p["titulo"], re.I))),
    "maquiavelo_titulo": ("El título nombra a Maquiavelo", lambda p: bool(re.search(r"maquiavel", p["titulo"], re.I))),
    "numero_titulo": ("El título lleva un número", lambda p: bool(re.search(r"\d", p["titulo"]))),
    "pregunta_titulo": ("El título es una pregunta / 'Por qué…'",
                        lambda p: "?" in p["titulo"] or bool(re.match(r"\s*¿?por qu[ée]", p["titulo"], re.I))),
    "como_titulo": ("El título empieza por 'Cómo…'", lambda p: bool(re.match(r"\s*¿?c[óo]mo", p["titulo"], re.I))),
    "segunda_persona_titulo": ("El título habla de 'tú/te/tu'", lambda p: bool(re.search(r"\b(t[uú]|te|ti)\b", p["titulo"], re.I))),
    "manipulador_titulo": ("El título menciona manipulación/manipulador", lambda p: bool(re.search(r"manipul", p["titulo"], re.I))),
    "largo_corto_12min": ("Largo de menos de 12 min", lambda p: p["dur"] < 720 if p["tipo"] == "largo" else None),
    "miniatura_duelo": ("Miniatura en duelo (dos rostros)", lambda p: p.get("duelo") if p["tipo"] == "largo" else None),
    "publicado_finde": ("Publicado en sábado o domingo", lambda p: dt.date.fromisoformat(p["publicado"]).weekday() >= 5),
}


def piezas_locales():
    """Rasgos de producción desde output/*/ (guion.json, publicado.json)."""
    out = {}
    for pub in glob.glob(os.path.join("output", "*", "publicado.json")):
        carpeta = os.path.dirname(pub)
        prod = os.path.basename(carpeta)
        try:
            guion = json.load(open(os.path.join(carpeta, "guion", "guion.json"), encoding="utf-8"))
        except Exception:
            guion = {}
        prueba = guion.get("prueba") or {}
        for pieza, url in json.load(open(pub, encoding="utf-8")).items():
            vid = url.rstrip("/").rsplit("/", 1)[-1]
            info = {"produccion": prod, "pieza": pieza, "tema": guion.get("tema", "")}
            if pieza == "largo":
                info["duelo"] = bool((guion.get("largo") or {}).get("miniatura", {}).get("duelo"))
            if pieza in (prueba.get("piezas") or []):
                info["prueba"] = prueba.get("variable")
            out[vid] = info
    return out


def med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def actualizar(interactivo):
    yt, an = publicar.servicio(None, interactivo), publicar.analytics(None, interactivo)
    import reporte
    _, vids = reporte.videos_del_canal(yt)
    locales = piezas_locales()
    hoy = dt.date.today()
    ultimo = sorted(glob.glob(os.path.join("canales", "reportes", "*_la_mente_observadora.json")))
    rep = {v["id"]: v for v in json.load(open(ultimo[-1], encoding="utf-8"))["videos"]} if ultimo else {}

    registro = []
    for vid, v in vids.items():
        if v["estado"] != "public":
            continue
        pub = dt.date.fromisoformat(v["publicado"])
        edad = (hoy - pub).days
        p = {"id": vid, **v, **locales.get(vid, {}), "edad_dias": edad, "vistas_7d": None}
        if edad >= 7:
            r = reporte.q(an, startDate=pub.isoformat(), endDate=(pub + dt.timedelta(days=6)).isoformat(),
                          metrics="views,subscribersGained", filters=f"video=={vid}")
            p["vistas_7d"] = r[0]["views"] if r else 0
            p["subs_7d"] = r[0]["subscribersGained"] if r else 0
        rp = rep.get(vid, {})
        p.update({"pct_visto": rp.get("pct"), "impresiones": rp.get("imp"), "ctr": rp.get("ctr")})
        registro.append(p)

    for tipo in ("largo", "short"):
        m = med([p["vistas_7d"] for p in registro if p["tipo"] == tipo])
        for p in registro:
            if p["tipo"] == tipo and p["vistas_7d"] is not None and m:
                p["x_mediana_7d"] = round(p["vistas_7d"] / m, 2)
    for p in registro:
        p["rasgos"] = {k: f(p) for k, (_, f) in RASGOS.items() if f(p) is not None}

    os.makedirs(DIR, exist_ok=True)
    previas = {}
    ruta_estado = os.path.join(DIR, "estado_reglas.json")
    if os.path.exists(ruta_estado):
        previas = json.load(open(ruta_estado, encoding="utf-8"))

    reglas, estado = [], {}
    for tipo in ("short", "largo"):
        base = [p for p in registro if p["tipo"] == tipo and p.get("x_mediana_7d") is not None]
        for k, (desc, _) in RASGOS.items():
            con = [p["x_mediana_7d"] for p in base if p["rasgos"].get(k) is True]
            sin = [p["x_mediana_7d"] for p in base if p["rasgos"].get(k) is False]
            if not con or not sin:
                continue
            mc, ms = med(con), med(sin)
            ratio = mc / ms if ms else None
            clave = f"{tipo}:{k}"
            if len(con) >= MIN_N and len(sin) >= MIN_N and ratio and ratio >= UMBRAL_OK:
                st = "CONFIRMADA"
            elif previas.get(clave) == "CONFIRMADA" and ratio is not None and ratio < UMBRAL_MAL:
                st = "RETIRADA"
            else:
                st = "HIPÓTESIS"
            estado[clave] = st
            reglas.append({"tipo": tipo, "rasgo": k, "desc": desc, "estado": st, "n_con": len(con), "n_sin": len(sin),
                           "med_con": round(mc, 2), "med_sin": round(ms, 2), "ratio": round(ratio, 2) if ratio else None})

    json.dump({"fecha": hoy.isoformat(), "canal": "La Mente Observadora (español)", "piezas": registro},
              open(os.path.join(DIR, "registro.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(estado, open(ruta_estado, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    orden = {"CONFIRMADA": 0, "RETIRADA": 1, "HIPÓTESIS": 2}
    reglas.sort(key=lambda r: (orden[r["estado"]], -(r["ratio"] or 0)))
    L = ["# Reglas aprendidas — La Mente Observadora (español)",
         f"Actualizado {hoy.isoformat()} con {len(registro)} piezas públicas. Métrica: vistas a 7 días como múltiplo de la mediana "
         f"del mismo tipo (Analytics API). CONFIRMADA = ≥{MIN_N} con y ≥{MIN_N} sin, y cociente ≥{UMBRAL_OK}. "
         "Ojo: correlación, no causa (los rasgos se mezclan entre sí y con la fecha).", "",
         "| Estado | Tipo | Rasgo | Con (n) | Sin (n) | Mediana con | Mediana sin | Cociente |",
         "|---|---|---|---|---|---|---|---|"]
    L += [f"| {r['estado']} | {r['tipo']} | {r['desc']} | {r['n_con']} | {r['n_sin']} | {r['med_con']}x | {r['med_sin']}x | "
          f"{r['ratio']}x |" for r in reglas]
    L += ["", "## Cómo se usan", "- 80 %: cada producción aplica las reglas CONFIRMADAS.",
          "- 20 %: una sola variable nueva por producción, anotada en guion.json como "
          "`\"prueba\": {\"variable\": \"…\", \"piezas\": [\"S3\"]}`.",
          "- Una regla RETIRADA deja de aplicarse. Las HIPÓTESIS con más cociente son las candidatas a probar."]
    pruebas = [p for p in registro if p.get("prueba")]
    if pruebas:
        L += ["", "## Pruebas registradas", "| Pieza | Variable | Vistas 7 d | x mediana |", "|---|---|---|---|"]
        L += [f"| {p['titulo'][:50]} | {p['prueba']} | {p['vistas_7d']} | {p.get('x_mediana_7d')} |" for p in pruebas]
    open(os.path.join(DIR, "reglas.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(os.path.join(DIR, "reglas.md"), f"({len(registro)} piezas)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("accion", choices=["actualizar"])
    ap.add_argument("--no-interactivo", action="store_true")
    a = ap.parse_args()
    try:
        actualizar(not a.no_interactivo)
    except publicar.TokenInvalido as e:
        print("ALERTA:", e)
        return 2


if __name__ == "__main__":
    sys.exit(main())
