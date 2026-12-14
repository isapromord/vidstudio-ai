"""Imágenes hero generadas EN LOCAL (GPU, gratis, sin Flow ni créditos).

Usa Z-Image Turbo (Tongyi-MAI, Apache 2.0) comprimido a 4 bits en el entorno aparte C:\\Users\\howar\\sd-local (PyTorch CUDA + diffusers).
Lee guion/guion.json (campo `visual` de cada escena) y, si existe, guion/scene_plan.json
(solo genera las `hero_scenes`). Escribe imagenes/<ID>.png: 16:9 para el largo y 9:16 para los Shorts.

Uso (con el Python del entorno sd-local):
  C:\\Users\\howar\\sd-local\\Scripts\\python.exe generar_imagenes.py output/<carpeta> [--ids L01,S1_01]
      [--steps 9] [--seed 7] [--variantes 1] [--sobrescribir] [--prueba]
Con --variantes 2 deja candidatas en imagenes/_candidatas/: revisarlas MIRÁNDOLAS y, si la _2 se ajusta
mejor al `visual`, copiarla encima de <ID>.png. Tiempo medido: ~30-95 s por imagen en la RTX 3080 de 8 GB.
--prueba: imprime los prompts sin cargar el modelo.
"""
import argparse, json, os, sys, time

# Prueba 2026-12-01 (mismas 2 escenas): Z-Image Turbo siguió el guion (hilo dorado, trono) en 30-95 s.
# SDXL base y Juggernaut XL lo ignoraban; FLUX.2 klein 4B se veía bien pero tardaba ~120 s.
MODELO = "Tongyi-MAI/Z-Image-Turbo"
ESTILO = "Dark cinematic photograph, chiaroscuro lighting, film grain, no text."
# Estilo del episodio (guion.json → "estilo_visual"), el mismo de las miniaturas de miniaturas_ia.py (estudio 2026-12-13)
ESTILOS = {
    "oscuro": ESTILO,
    "pintura": "Warm cinematic digital painting, golden and amber light, rich detail, painterly brush strokes, "
               "Renaissance Italy atmosphere, full frame composition, no text, no letters.",
    "grabado": "Vintage sepia pen-and-ink engraving illustration, fine cross-hatching, aged parchment texture, "
               "classic 19th century book illustration, full frame, no text, no letters.",
    "rojo": "Dramatic epic digital painting, intense red and orange light, glowing embers, high contrast, cinematic, "
            "painterly, full frame, no text, no letters.",
}
# Pergaminos, cartas y libros salían con letras inventadas (chino incluido, 2026-12-14): pedir la superficie en blanco
ESCRITOS = ("scroll", "parchment", "letter", "book", "page", "sign", "map", "inscription", "document", "note", "manuscript", "tablet")
SIN_ESCRITURA = "The surface is completely blank: no writing, no characters, no letters, no symbols."
MAQUIAVELO = "Niccolò Machiavelli has short cropped dark hair, a clean-shaven narrow face, thin lips and a black Renaissance robe."
TAMANOS = {"16:9": (1344, 768), "9:16": (768, 1344)}


def escenas(carpeta):
    g = json.load(open(os.path.join(carpeta, "guion", "guion.json"), encoding="utf-8"))
    out = [(e["id"], "16:9", e.get("visual", "")) for e in g.get("largo", {}).get("escenas", [])]
    for s in g.get("shorts", []):
        out += [(e["id"], "9:16", e.get("visual", "")) for e in s.get("escenas", [])]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("--ids", default="")
    ap.add_argument("--steps", type=int, default=9)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--sobrescribir", action="store_true")
    ap.add_argument("--prueba", action="store_true")
    ap.add_argument("--variantes", type=int, default=1,
                    help="candidatas por escena en imagenes/_candidatas/; la _1 se copia como <ID>.png")
    ap.add_argument("--modelo", default=MODELO)
    a = ap.parse_args()

    carpeta = a.carpeta if os.path.isdir(a.carpeta) else os.path.join("output", a.carpeta)
    todas = escenas(carpeta)
    ruta_plan = os.path.join(carpeta, "guion", "scene_plan.json")
    plan = json.load(open(ruta_plan, encoding="utf-8")) if os.path.exists(ruta_plan) else {}
    guion = json.load(open(os.path.join(carpeta, "guion", "guion.json"), encoding="utf-8"))
    estilo = ESTILOS.get(guion.get("estilo_visual") or guion.get("largo", {}).get("estilo_visual") or plan.get("estilo_visual") or "oscuro", ESTILO)
    if plan.get("imagenes_plan"):  # ilustración por escena (varias por escena: L05, L05_b, L05_c…)
        todas = [(x["archivo"], x["fmt"], x["visual"]) for x in plan["imagenes_plan"]]
    if a.ids:
        ids = set(a.ids.split(","))
        quiero = {t[0] for t in todas if t[0] in ids or t[0].split("_")[0] in ids or t[0].rsplit("_", 1)[0] in ids}
    else:
        if not plan:
            sys.exit("Falta guion/scene_plan.json: ejecuta antes `python script_dna.py plan <carpeta>` o pasa --ids")
        quiero = {t[0] for t in todas} if plan.get("imagenes_plan") else set(plan["hero_scenes"])
    trabajo = [t for t in todas if t[0] in quiero]
    faltan = quiero - {t[0] for t in trabajo}
    if faltan:
        print("AVISO: IDs sin escena en guion.json:", sorted(faltan))
    destino = os.path.join(carpeta, "imagenes")
    os.makedirs(destino, exist_ok=True)
    if not a.sobrescribir:
        trabajo = [t for t in trabajo if not os.path.exists(os.path.join(destino, t[0] + ".png"))]
    if a.prueba or not trabajo:
        for eid, fmt, vis in trabajo:
            print(f"{eid} ({fmt}): {vis}. {estilo}")
        print(f"{len(trabajo)} imágenes por generar")
        return

    os.environ.setdefault("USE_HUB_KERNELS", "NO")  # los kernels del Hub piden triton, que no hay en Windows
    import torch
    import shutil
    from diffusers import DiffusionPipeline
    from diffusers.quantizers import PipelineQuantizationConfig
    if not torch.cuda.is_available():
        sys.exit("ERROR: no hay GPU CUDA disponible")
    # Sin comprimir ocupa ~12 GB y desborda los 8 GB de VRAM (cada imagen pasaba de 10 min).
    q = PipelineQuantizationConfig(quant_backend="bitsandbytes_4bit",
        quant_kwargs={"load_in_4bit": True, "bnb_4bit_quant_type": "nf4", "bnb_4bit_compute_dtype": torch.bfloat16},
        components_to_quantize=["transformer", "text_encoder"])
    pipe = DiffusionPipeline.from_pretrained(a.modelo, torch_dtype=torch.bfloat16, quantization_config=q)
    pipe.enable_model_cpu_offload()
    log = []
    cand = os.path.join(destino, "_candidatas")
    os.makedirs(cand, exist_ok=True)
    for i, (eid, fmt, vis) in enumerate(trabajo, 1):
        w, h = TAMANOS[fmt]
        for v in range(1, a.variantes + 1):
            t0 = time.time()
            seed = a.seed + i * 100 + v
            img = pipe(prompt=f"{vis}. {MAQUIAVELO if 'achiavel' in vis or 'Florentine' in vis else ''} {SIN_ESCRITURA if any(w in vis.lower() for w in ESCRITOS) else ''} {estilo}", width=w, height=h,
                       num_inference_steps=a.steps, guidance_scale=0.0,
                       generator=torch.Generator("cpu").manual_seed(seed)).images[0]
            ruta = os.path.join(cand, f"{eid}_{v}.png")
            img.save(ruta)
            print(f"[{i}/{len(trabajo)} v{v}] {ruta} {w}x{h} {time.time() - t0:.0f}s", flush=True)
            log.append({"id": eid, "variante": v, "formato": fmt, "visual": vis, "seed": seed, "modelo": a.modelo})
        shutil.copy(os.path.join(cand, f"{eid}_1.png"), os.path.join(destino, eid + ".png"))
    with open(os.path.join(destino, "_generadas_local.json"), "a", encoding="utf-8") as f:
        for r in log:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
