# Visuales: gratis, sin IA de pago

**Desde 2026-12-13: una ilustración por cada ~6 s de narración** (exigencia del usuario: "las animaciones son las mismas en todos los videos"). Los canales nuevos que crecen usan ilustraciones a pantalla completa, una distinta cada pocos segundos, con movimiento de cámara.
- `script_dna.py plan` asigna `illustration` a casi todas las escenas, con 1-4 imágenes cada una (`L05`, `L05_b`, `L05_c`…) y la lista completa en `imagenes_plan`.
  - Plantillas de código solo en: capítulos (`law_chapter_card`), el cierre del largo (`stoic_command_cta`) y 1 de cada ~6 escenas del largo (lista o comparación).
  - Los Shorts son 100 % ilustrados, sin tarjeta de cierre.
- `IllustrationScene` (Remotion): imagen a pantalla completa; cambia de encuadre cada ~3 s (acercar, alejar, paneo, primer plano del tercio superior) y hace un fundido corto entre imágenes. Sin marcos ni rótulos.
- **Estilo del episodio:** `guion.json` → `"estilo_visual"`: `pintura` (cálida, por defecto), `grabado`, `rojo` u `oscuro` (el anterior). Debe coincidir con el estilo de la miniatura A del largo, para que clic y video se vean iguales.
- **Prompts:** si una escena tiene `"visuales": [..]` (uno por imagen), se usan; si no, se derivan de `"visual"` con otro encuadre (primer plano, plano general, detalle). Escribir `visuales` en las escenas largas da mucha más variedad: hacerlo siempre que se pueda.
- **Maquiavelo:** pelo corto oscuro, sin barba, rostro delgado, túnica negra (`generar_imagenes.py` lo añade solo cuando el prompt lo nombra).
- **Tiempo:** ~170 imágenes por producción a ~30 s cada una (~1,5 h). Lo corre el piloto: no importa que tarde.
- **Recopilatorio:** el mismo estilo ilustrado, con `"seg_por_imagen": 8` en `guion.json` (~600 imágenes, ~5 h). Ver la sección del recopilatorio en `SKILL.md`.
- Antes del render: hoja de contacto de ~20 imágenes al azar y **mirarla**.

## Orden de prioridad
1. **Arte real** (`buscar_arte.py`), solo en las escenas con `"arte"` (retrato real clave); con estilos cálidos (`pintura`, `rojo`) usar poco, porque su etalonaje es frío: bustos, retratos y cuadros de Wikimedia Commons, unos 5 s por imagen.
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
