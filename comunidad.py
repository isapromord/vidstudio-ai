"""comunidad.py: imágenes 1080x1080 para publicaciones de Comunidad de La Mente Observadora.

Lee output/<prod>/comunidad/publicaciones.json (lo escribe Claude en cada ciclo):
  [{"id": "P1", "tipo": "cita|avance|encuesta|quiz|pregunta", "dia": "2026-12-12", "hora_utc": "18:00",
    "texto": "texto de la publicación", "opciones": ["..."],            # encuesta/quiz
    "imagen": {"fondo": "imagenes/S1_01.png", "titulo": "FRASE CORTA", "pie": "— Maquiavelo, El Príncipe"}}]
y genera comunidad/<id>.jpg para cada publicación con "imagen". Las encuestas van sin imagen.
Se publican y programan en YouTube (Crear > Publicación) con Chrome: la API no permite publicaciones.

Uso: python comunidad.py output/<prod>
"""
import json
import os
import sys
import textwrap

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
L = 1080
ORO, BLANCO, NEGRO = (229, 193, 88), (234, 234, 234), (11, 12, 16)


def fuente(tam, negrita=True):
    for p in (("C:/Windows/Fonts/impact.ttf",) if negrita else ()) + ("C:/Windows/Fonts/georgiab.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, tam)
    return ImageFont.load_default()


def tarjeta(fondo, titulo, pie, salida):
    img = Image.open(fondo).convert("RGB")
    # retrato a la izquierda (60 % del ancho), recorte centrado arriba
    w = int(L * 0.62)
    esc = max(w / img.width, L / img.height)
    img = img.resize((int(img.width * esc), int(img.height * esc)), Image.LANCZOS)
    x0 = (img.width - w) // 2
    img = img.crop((x0, 0, x0 + w, L))
    img = ImageEnhance.Brightness(img).enhance(0.8)
    lienzo = Image.new("RGB", (L, L), NEGRO)
    lienzo.paste(img, (0, 0))
    # degradado hacia la derecha para que el texto se lea
    grad = Image.new("L", (L, 1))
    for x in range(L):
        grad.putpixel((x, 0), int(255 * min(1, max(0, (x - w * 0.45) / (w * 0.55)))))
    lienzo = Image.composite(Image.new("RGB", (L, L), NEGRO), lienzo, grad.resize((L, L)))
    d = ImageDraw.Draw(lienzo)
    # texto en la mitad derecha, de 2 a 3 líneas por palabra clave
    caja_x, caja_w = int(L * 0.46), int(L * 0.50)
    tam = 96
    while tam > 40:
        f = fuente(tam)
        lineas = textwrap.wrap(titulo.upper(), width=max(6, int(caja_w / (tam * 0.48))))
        alto = len(lineas) * int(tam * 1.08)
        if alto < L * 0.62 and all(d.textlength(li, font=f) <= caja_w for li in lineas):
            break
        tam -= 4
    y = (L - alto) // 2 - 30
    for i, li in enumerate(lineas):
        color = ORO if i == len(lineas) - 1 else BLANCO
        d.text((caja_x, y), li, font=f, fill=color, stroke_width=3, stroke_fill=NEGRO)
        y += int(tam * 1.08)
    d.text((caja_x, y + 24), pie, font=fuente(30, negrita=False), fill=ORO)
    d.text((caja_x, L - 70), "LA MENTE OBSERVADORA", font=fuente(28, negrita=False), fill=(150, 150, 150))
    lienzo.filter(ImageFilter.SMOOTH_MORE)
    lienzo.save(salida, quality=92)


def main():
    carpeta = os.path.abspath(sys.argv[1])
    dirc = os.path.join(carpeta, "comunidad")
    pubs = json.load(open(os.path.join(dirc, "publicaciones.json"), encoding="utf-8"))
    for p in pubs:
        im = p.get("imagen")
        if not im:
            continue
        fondo = im["fondo"] if os.path.isabs(im["fondo"]) else os.path.join(carpeta, im["fondo"])
        out = os.path.join(dirc, f"{p['id']}.jpg")
        tarjeta(fondo, im["titulo"], im.get("pie", ""), out)
        print(out)


if __name__ == "__main__":
    main()
