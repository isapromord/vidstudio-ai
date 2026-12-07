# Estilo e identidad (ya implementado en director.py; no reinventar)

## Identidad (`brands_db.json` → `la_mente_observadora`)
- **Tono:** solemne, frío y analítico. Se habla de "tú", con frases cortas y español neutro.
- **Temas:** estoicismo, psicología defensiva y límites. El personaje es un busto romano estoico de piedra.
- **Paleta:** #0B0C10, #E5C158, #66FCF1 y #EAEAEA.
- **Voz:** edge-tts `es-US-AlonsoNeural`, rate -7 % y pitch -4 Hz (`engine.synthesize_voice`).

## Render, copiado del video de 2.5M `FrnvSaw9qSY`
- **Subtítulos karaoke** (exigencia del usuario, 2026-12-02; `StoicCaptions.tsx`): la palabra que se dice va en amarillo #FFE600 con borde negro, una sola a la vez; las ya dichas en blanco y las que faltan atenuadas. "Todo blanco no es llamativo".
- **Ritmo y texto:** subtítulos amarillos con borde y cortes de 2.5 a 3.5 s. Los títulos de capítulo van en caja roja con Impact blanco 92.
- **Sonido:** música oscura sin ritmo, whoosh al inicio y en cada capítulo del 16:9, y un boom de apertura. Sin ondas de sonido en pantalla.
- **Audio:**
  - Mezcla: voz + `assets/bg_dark.mp3` (unos 20 dB por debajo) + `sfx_boom.mp3` + `sfx_whoosh.mp3`.
  - Normalización: `loudnorm=I=-14:TP=-1.5:LRA=7` en una sola pasada, que deja entre -15.5 y -16 LUFS. El usuario lo aceptó; la doble pasada está pendiente.
- **Pausas:** largo 0.8 s entre escenas y cola de 1.5 s. Shorts 0.3 s y cola de 0.5 s, para quedar en 55 s o menos.
- **Acentos:** `corregir_con_guion` restaura las tildes que Whisper pierde. Después de editar, probarlo con `corregir_con_guion(["SI TU ERES"],"Si tú eres")`.
- **Zonas seguras de Shorts (1080x1920):** dejar libres la franja superior (y<200), la inferior (y>1440, donde van el título, el canal y el audio) y la columna derecha de botones (x>900, y>900). Para revisarlo, superponerlas con `drawbox` en un fotograma por escena; sobre fondo negro, a simple vista no se distinguen.
- **Shorts:** la miniatura es el fotograma 0, con la zona segura en y=480.

## Miniaturas del largo: la pieza que más clics decide (exigencia del usuario, 2026-12-02)
Estudio de las top del nicho (FrnvSaw9qSY 2.5M, yByI5qv30Sw 1.1M, vvh6RV-1wf0 1M, TJ8XmXuHL04 470K, dcRKRP7jKC0 284K). `crear_miniatura_lateral` lo aplica:
- **Dos patrones ganadores (los dos son válidos; la A/B decide):**
  1. **Lateral** (top de la búsqueda en español): fondo negro, figura grande a un lado (rostro claro, luz dramática) que se funde en negro, y el texto al otro lado. Nunca fondo gris.
  2. **Franja + ilustración** (top del **panel fijo del Observatorio**, snapshot 2026-12-01: WNw5PadpdH0 516K, ULiPgMZmUnE 482K, DmJnEVnMA6s 471K, fnuokO-jw-8 414K): franja negra arriba con 2-4 palabras ENORMES, una en rojo o verde ("DEJA QUE **HABLEN**"); debajo, una ilustración vívida y saturada (rojo/naranja) de Maquiavelo u otro personaje **actuando** una escena (la multitud lo señala y él ni se inmuta). Se genera con Z-Image local (prompt "Digital painting illustration…, vivid saturated red and orange…, no text").
- **Fuente obligatoria:** las miniaturas se comparan SIEMPRE con las top del panel fijo (`canales/observatorio/panel.json` y el último `snapshots/`), no con búsquedas sueltas.
- **Texto:** 2-4 líneas ENORMES en Impact con una **promesa o emoción hacia "tú"** ("HAZ QUE TU AUSENCIA DUELA", "SÉ FRÍO CON QUIEN TE DESPRECIA"). La línea clave va en amarillo y el resto en blanco con borde negro. **Nunca repetir el título**: lo complementa.
- **Figura:** retrato pintado con rostro iluminado (el Maquiavelo de Santi di Tito funciona). Los bustos de bronce oscuros o las estatuas con fondo recargado no sirven.
- **En `guion.json`**, `miniatura` del largo: `{"lineas": ["QUE TU","INDIFERENCIA","LES DUELA"], "clave": 2, "figura": "S1_01", "zoom": 1.5, "fx": 0.5, "fy": 0.2}`.
- **Proceso obligatorio:**
  1. Generar 3 variantes (figura y texto distintos).
  2. Ponerlas en una hoja junto a 4 top actuales del nicho (bajar `i.ytimg.com/vi/<id>/maxresdefault.jpg`).
  3. Elegir la que esté a la par y **mirarla**. Si ninguna lo está, rehacerla.
- **Prueba A/B (siempre, en el largo):** las 3 variantes que estén a la par se suben en Studio (Chrome) → detalles del video → "A/B Testing" → "Thumbnail only" → Set test → Save. Las variantes deben probar ideas distintas (p. ej. dolor / curiosidad / invulnerabilidad), no solo colores. La ganadora y su CTR van al informe, y la idea ganadora se convierte en regla en `aprendizaje`.
- **Primer caso:** "El arte de ser indiferente". La v1 tenía una franja débil y se cambió por la v2 lateral el 2026-12-02, antes de que saliera. La A/B prueba tres ideas:
  - A: lateral, Maquiavelo, "QUE TU INDIFERENCIA LES DUELA";
  - B: lateral, Marco Aurelio, "IGNÓRALOS Y MIRA QUÉ PASA";
  - D: franja + ilustración, "DEJA QUE HABLEN".

  Medir su CTR en el informe.
  Leída el 2026-12-07: seguía en curso, sin ganadora.
- **Segundo caso** ("7 peticiones", 2026-12-07). La A/B prueba:
  - A: lateral, Maquiavelo, "TE CREEN DEMASIADO FÁCIL" (herida);
  - B: lateral, el amigo que sonríe mientras el otro firma, "TE SONRÍE Y TE USA" (sospecha);
  - C: franja + ilustración roja, manos que piden, "NO RESPONDAS HOY" (orden).
- **Shorts** (`crear_portada_short`; estudio de portadas top: TfqzUNxWt0I 18M, jI8tmsamDqI 67K, OsQWEola0r0 52K):
  - Lo que gana es un **ROSTRO grande** que llene la pantalla. Nunca objetos sin cara (muñeco, cadena, vela, silueta).
  - Texto: 2-3 líneas enormes en y≈980-1400 y x 100-980, con la línea clave en amarillo.
  - En `guion.json`, cada `miniatura` de Short: `{"figura","lineas","clave","zoom","fx","fy"}`. (fx, fy) es la posición del rostro.
  - **Se sube por API** (`thumbnails.set` → la respuesta trae `shortsAspectRatio`). Se puede cambiar sin volver a renderizar.
  - El fotograma 0 del video también la lleva si se renderiza después de generarla.
  - Mirar la hoja de las 7 antes de subir. Variar el encuadre si un mismo retrato se repite.
- **Formato:** sin nombre de canal y en JPG de menos de 2 MB.
