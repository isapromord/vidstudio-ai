"""Miniaturas del largo al estilo de las top del nicho (estudio 2026-12-13, references/estilo.md).

Genera la ilustración con Z-Image local (gratis) y le pone el texto según el estilo:
  grabado  sepia a pluma, texto oscuro arriba a la izquierda (ref. "ES UNA TRAMPA— NO ACEPTES", 207K)
  calido   foto cálida de un hombre mayor, serif negra con la palabra clave en caja amarilla (ref. "NO HABLES DE TU VIDA", 477K)
  rojo     pintura épica roja/naranja, Impact blanco con la clave en naranja (ref. "DEJA DE SER BUENO…", 887K)
  estatua  portada 9:16 de Short: estatua de mármol dorada y letras doradas (ref. "APRENDE A CALLAR", 1.6M)

Especificación en output/<carpeta>/largo/miniaturas_ia.json:
  {"variantes": [{"id": "A", "estilo": "grabado", "prompt": "...", "lineas": ["TE ESTÁ PROBANDO—", "NO REACCIONES"],
                  "clave": 0, "seed": 11}, ...]}
  Con "pieza": "S1" la variante es la portada de ese Short (estilo estatua) y va a shorts/S1_miniatura.jpg.

Uso (con el Python de sd-local, que tiene la GPU y PIL):
  C:\\Users\\howar\\sd-local\\Scripts\\python.exe miniaturas_ia.py output/<carpeta> [--solo-texto] [--ids A,B]
Salida: largo/ab_<id>.jpg (la A también como largo_miniatura.jpg) y largo/miniaturas_ia_hoja.jpg para mirarlas.
"""
import argparse
import json
import os
import shutil
import sys
import time

from PIL import Image, ImageDraw, ImageFilter, ImageFont

F = "C:/Windows/Fonts/"
IMPACT, SERIF = F + "impact.ttf", F + "georgiab.ttf"
ESTILOS = {
    "grabado": "Vintage sepia pen-and-ink engraving illustration, fine cross-hatching, aged parchment paper texture, "
               "classic 19th century book illustration. The upper left third of the image is plain empty parchment. no text, no letters.",
    "calido": "Warm golden-hour photograph, cozy interior, soft window light, shallow depth of field, photorealistic, sharp face, "
              "the left half of the frame is soft blurred background. no text.",
    "rojo": "Dramatic epic digital painting, intense red and orange backlight, glowing embers, smoky dark background on the left, "
            "high contrast, cinematic, painterly. no text, no letters.",
    "estatua": "Golden-veined white marble statue, warm golden rim light, dark ancient Roman temple columns in the background, "
               "dramatic cinematic lighting, highly detailed. no text.",
}
W, H = 1280, 720


def fuente(path, texto, ancho, size):
    while size > 24:
        f = ImageFont.truetype(path, size)
        if f.getbbox(texto)[2] <= ancho:
            return f
        size -= 4
    return ImageFont.truetype(path, size)


def ajustar(im, w, h):
    """Escala y recorta al centro a w x h."""
    r = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def sombra(im, xy, texto, f, relleno, borde=5, color_borde=(0, 0, 0)):
    capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(capa).text((xy[0] + 5, xy[1] + 7), texto, font=f, fill=(0, 0, 0, 210), stroke_width=borde, stroke_fill=(0, 0, 0, 210))
    im.alpha_composite(capa.filter(ImageFilter.GaussianBlur(8)))
    ImageDraw.Draw(im).text(xy, texto, font=f, fill=relleno, stroke_width=borde, stroke_fill=color_borde)


def dorado(im, xy, texto, f, borde=5):
    w, h = im.size
    mascara = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mascara).text(xy, texto, font=f, fill=255)
    bb = f.getbbox(texto)
    y0, y1 = xy[1] + bb[1], xy[1] + bb[3]
    grad = Image.new("RGBA", (w, h))
    g = ImageDraw.Draw(grad)
    for y in range(h):
        t = min(1, max(0, (y - y0) / max(1, y1 - y0)))
        c = (255, int(236 - 100 * t), int(150 - 110 * t)) if t < .5 else (225, int(160 + 30 * (t - .5)), 45)
        g.line([(0, y), (w, y)], fill=c + (255,))
    capa = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(capa).text((xy[0] + 4, xy[1] + 8), texto, font=f, fill=(0, 0, 0, 230), stroke_width=borde + 3, stroke_fill=(0, 0, 0, 230))
    im.alpha_composite(capa.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(im).text(xy, texto, font=f, fill=(70, 35, 5), stroke_width=borde, stroke_fill=(70, 35, 5))
    im.paste(grad, (0, 0), mascara)


def componer(arte, v, salida):
    estilo, lineas, clave = v["estilo"], v["lineas"], v.get("clave", len(v["lineas"]) - 1)
    if estilo == "estatua":
        im = ajustar(Image.open(arte).convert("RGB"), 1080, 1920).convert("RGBA")
        y = 820  # texto entre y≈820 y 1440 (zona segura de Shorts, references/estilo.md)
        for i, t in enumerate(lineas):
            if i == len(lineas) - 1 and len(lineas) >= 3:  # última línea: cinta dorada
                f = fuente(SERIF, t, 760, 70)
                tw = f.getbbox(t)[2]
                x = (1080 - tw) // 2
                ImageDraw.Draw(im).rounded_rectangle([x - 30, y + 20, x + tw + 30, y + 120], 18, fill=(205, 140, 30), outline=(255, 225, 130), width=4)
                ImageDraw.Draw(im).text((x, y + 32), t, font=f, fill=(40, 20, 0))
            else:
                f = fuente(SERIF, t, 900 if i == clave else 760, 260 if i == clave else 120)
                dorado(im, ((1080 - f.getbbox(t)[2]) // 2, y), t, f, borde=7 if i == clave else 5)
                y += f.getbbox(t)[3] + 30
        im.convert("RGB").save(salida, quality=92)
        return
    im = ajustar(Image.open(arte).convert("RGB"), W, H).convert("RGBA")
    d = ImageDraw.Draw(im)
    if estilo == "grabado":
        fs = [fuente(IMPACT, t, 620, 150) for t in lineas]
        alto = sum(f.getbbox(t)[3] + 22 for f, t in zip(fs, lineas))
        ancho = max(f.getbbox(t)[2] for f, t in zip(fs, lineas))
        velo = Image.new("RGBA", im.size, (0, 0, 0, 0))  # pergamino detrás del texto: legible aunque la figura invada
        ImageDraw.Draw(velo).rectangle([10, 10, 70 + ancho, 50 + alto], fill=(236, 222, 193, 205))
        im.alpha_composite(velo.filter(ImageFilter.GaussianBlur(22)))
        d = ImageDraw.Draw(im)
        y = 34
        for i, (f, t) in enumerate(zip(fs, lineas)):
            d.text((40, y), t, font=f, fill=(140, 22, 22) if i == clave else (25, 20, 18))
            y += f.getbbox(t)[3] + 22
    elif estilo == "calido":
        velo = Image.new("RGBA", im.size, (0, 0, 0, 0))
        vd = ImageDraw.Draw(velo)
        for x in range(720):
            vd.line([(x, 0), (x, H)], fill=(255, 248, 235, int(165 * (1 - x / 720))))
        im.alpha_composite(velo)
        d = ImageDraw.Draw(im)
        y = 40
        for i, t in enumerate(lineas):
            f = fuente(SERIF, t, 600, 150 if len(t) <= 4 else 130)
            bb = f.getbbox(t)
            if i == clave:
                d.rectangle([38, y + bb[1] - 12, 40 + bb[2] + 26, y + bb[3] + 14], fill=(250, 200, 20))
                d.text((52, y), t, font=f, fill=(15, 15, 15))
            else:
                d.text((50, y), t, font=f, fill=(15, 15, 15))
            y += bb[3] + 40
    else:  # rojo
        y = 50
        for i, t in enumerate(lineas):
            f = fuente(IMPACT, t, 620, 175)
            sombra(im, (45, y), t, f, (255, 120, 20) if i == clave else (255, 255, 255))
            y += f.getbbox(t)[3] + 18
    im.convert("RGB").save(salida, quality=92)


def hoja(rutas, salida):
    """Arriba las del largo (2 por fila), abajo las portadas de Shorts en una tira."""
    tw, th, vw, vh = 640, 360, 256, 455
    ims = [Image.open(r).convert("RGB") for r in rutas]
    hz, vt = [i for i in ims if i.width > i.height], [i for i in ims if i.width <= i.height]
    filas = (len(hz) + 1) // 2
    ancho = max(tw * 2, vw * len(vt))
    s = Image.new("RGB", (ancho, th * filas + (vh if vt else 0)), "white")
    for i, im in enumerate(hz):
        s.paste(ajustar(im, tw, th), ((i % 2) * tw, (i // 2) * th))
    for i, im in enumerate(vt):
        s.paste(im.resize((vw, vh)), (i * vw, th * filas))
    s.save(salida, quality=88)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("--solo-texto", action="store_true", help="no genera arte: recompone el texto sobre el arte que ya hay")
    ap.add_argument("--ids", default="")
    a = ap.parse_args()
    carpeta = a.carpeta if os.path.isdir(a.carpeta) else os.path.join("output", a.carpeta)
    spec = json.load(open(os.path.join(carpeta, "largo", "miniaturas_ia.json"), encoding="utf-8"))
    vs = [v for v in spec["variantes"] if not a.ids or v["id"] in a.ids.split(",")]
    dir_arte = os.path.join(carpeta, "largo", "_arte")
    os.makedirs(dir_arte, exist_ok=True)
    faltan = [v for v in vs if not os.path.exists(os.path.join(dir_arte, v["id"] + ".png"))]
    if faltan and not a.solo_texto:
        os.environ.setdefault("USE_HUB_KERNELS", "NO")
        import torch
        from diffusers import DiffusionPipeline
        from diffusers.quantizers import PipelineQuantizationConfig
        q = PipelineQuantizationConfig(quant_backend="bitsandbytes_4bit",
            quant_kwargs={"load_in_4bit": True, "bnb_4bit_quant_type": "nf4", "bnb_4bit_compute_dtype": torch.bfloat16},
            components_to_quantize=["transformer", "text_encoder"])
        pipe = DiffusionPipeline.from_pretrained("Tongyi-MAI/Z-Image-Turbo", torch_dtype=torch.bfloat16, quantization_config=q)
        pipe.enable_model_cpu_offload()
        for v in faltan:
            w, h = (768, 1344) if v["estilo"] == "estatua" else (1344, 768)
            t0 = time.time()
            img = pipe(prompt=f'{v["prompt"]} {ESTILOS[v["estilo"]]}', width=w, height=h, num_inference_steps=9, guidance_scale=0.0,
                       generator=torch.Generator("cpu").manual_seed(v.get("seed", 11))).images[0]
            img.save(os.path.join(dir_arte, v["id"] + ".png"))
            print(f'arte {v["id"]} ({v["estilo"]}) {time.time() - t0:.0f}s', flush=True)
    hechas = []
    for v in vs:
        arte = os.path.join(dir_arte, v["id"] + ".png")
        if not os.path.exists(arte):
            print("SIN ARTE:", v["id"])
            continue
        if v.get("pieza"):
            salida = os.path.join(carpeta, "shorts", f'{v["pieza"]}_miniatura.jpg')
        else:
            salida = os.path.join(carpeta, "largo", f'ab_{v["id"]}.jpg')
        componer(arte, v, salida)
        if v["id"] == "A" and not v.get("pieza"):
            shutil.copy(salida, os.path.join(carpeta, "largo", "largo_miniatura.jpg"))
        hechas.append(salida)
        print("ok", os.path.relpath(salida, carpeta))
    if hechas:
        hoja(hechas, os.path.join(carpeta, "largo", "miniaturas_ia_hoja.jpg"))


if __name__ == "__main__":
    sys.exit(main())
