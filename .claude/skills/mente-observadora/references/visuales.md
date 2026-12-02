# Visuales: gratis, sin IA de pago

Solo las **escenas hero** de `guion/scene_plan.json` llevan imagen: unas 15, que son 8 del largo y la primera de cada Short. El resto son animaciones de Remotion hechas en código, en `remotion-engine/src/scenes/`. Esas escenas son:
- `DataInsight`, `HeroParallax`, `HistoricalArchive`, `KineticQuote`, `LawChapterCard`;
- `MachiavelliStoicDuel`, `PsychologicalScale`, `StoicCommandCTA`, `TacticDiagramSVG`, `WeakVsStoicMatrix`.

## Orden de prioridad
1. **Arte real** (`buscar_arte.py`): bustos, retratos y cuadros de Wikimedia Commons, unos 5 s por imagen.
   - Licencias aceptadas: Public domain, CC0, CC BY y CC BY-SA. Con CC BY y CC BY-SA el crédito es obligatorio.
   - Toma el mejor entre los 3 resultados más relevantes y recorta a 16:9 o 9:16 subiendo el encuadre hacia las caras.
   - Aplica el **etalonaje del canal** (desatura, oscurece, azul frío y viñeta) para que foto, cuadro y grabado parezcan una sola pieza. `--sin-grado` lo quita.
   - No repite una obra dentro de la misma producción.
   - Escribe `imagenes/creditos.json` y `copy/creditos.md`. `director.py copy` añade a cada descripción los créditos de las imágenes que usa esa pieza.
   - `--prueba` muestra los candidatos sin descargar nada.
2. **Z-Image Turbo local** (`generar_imagenes.py`, entorno `C:\Users\howar\sd-local`): para conceptos que no existen como obra (balanza con moneda y corazón de piedra, hilo dorado…).
   - Escribe el `visual` + estilo "dark cinematic photograph, chiaroscuro". 4 bits; tarda unos 2 min en cargar y luego unos 40 s por imagen (medido el 2026-12-02).
   - Solo genera lo que aún no existe en `imagenes/`. `--variantes 2` deja candidatas en `imagenes/_candidatas/`.
3. **Biblioteca propia** (`output/*/imagenes/*.png`): solo para el personaje recurrente, el busto estoico. Elegir **mirando** y no repetir dentro de la producción.

## Descartados (no volver a usar)
Flow, vidIQ (`image_generate`), Higgsfield y Gemini/Imagen fallaron por créditos, bloqueos o cuota (429). SDXL y Juggernaut ignoraban el prompt. FLUX.2 klein daba buen resultado pero tardaba unos 120 s por imagen.

## Comprobar siempre
Montar una hoja de contacto y **mirarla** antes de renderizar:
```
ffmpeg -i L01.png -i S1_01.png -i S2_01.png -filter_complex "[0]scale=-1:540[a];[1]scale=-1:540[b];[2]scale=-1:540[c];[a][b][c]hstack=3" hoja.jpg
```
Hay que rechazar una imagen si:
- tiene texto incrustado;
- tiene un fondo que choca con el estilo (p. ej. una reja verde);
- no se ve la cara en el recorte;
- no corresponde a la narración.

En ese caso hay que afinar el `arte` (p. ej. añadir "painting" o el museo) o quitarlo para que la escena pase a Z-Image.
