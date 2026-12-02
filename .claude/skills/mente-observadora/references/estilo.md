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

## Miniaturas (patrón de los canales top; `crear_miniatura` ya lo aplica)
- **Imagen:** rostros o bustos enormes y colores saturados. Si es duelo (`"duelo": true`), dos rostros con la mitad izquierda roja y la derecha dorada.
- **Texto:** 2 líneas en Impact. La palabra clave va en caja amarilla con texto negro y la otra en blanco con borde negro.
- **Formato:** sin nombre de canal y en JPG de menos de 2 MB.
- **Antes de subir:** compararla con las top del nicho. Si no está a la par, rehacerla.
