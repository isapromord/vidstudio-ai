# Playbook universal de producción (válido para CUALQUIER canal/tema)

Lo aprendido, separado de lo propio de cada canal. Perfil del canal: `canales/<canal>.md`. Para un canal nuevo: copiar `canales/_plantilla.md`, rellenarlo y pasar `--canal <ID>` a `publicar.py`.

## 1. Principios (del usuario)
- Imitar lo que funciona: estudiar los videos/canales con MÁS VISTAS del nicho (no seguidores): arquitectura, ritmo, música, subtítulos, miniaturas. Análisis completo, incluido audio real (skill `analizar-referencia`).
- Cambios de guion solo con aprobación. Nada público ni gasto de créditos sin aprobación en las pausas.
- Respaldo antes de modificar archivos existentes; no borrar fuera de `output/`; errores: texto exacto, sin adivinar.

## 2. Producción (formato)
- 1 largo 16:9 (8-10 min, cortes ~5.5 s) + 5 Shorts 9:16 (45-55 s, cortes ~2.2 s). Ninguna escena visual repetida entre piezas.
- Gancho con AVANCE en el inicio y pago en el cierre. Subtítulos amarillos con borde, títulos de capítulo en caja roja, música oscura sin ritmo, boom de apertura y whoosh por capítulo.
- Pausas: largo 0.8 s/escena (cola 1.5); Shorts 0.3 s (cola 0.5) para ≤55 s.
- Audio: loudnorm de una pasada da -15.5/-16 LUFS (aceptado); dos pasadas llegarían a -14.
- Subtítulos: Whisper omite tildes → `corregir_con_guion`. Cuidado con `sed` sobre regex.
- Render completo ~25-30 min, en segundo plano. Verificar siempre duración, LUFS, un fotograma de subtítulos y de título.

## 3. Miniaturas (patrón top, verificado con vidIQ)
- Rostros/bustos enormes, duelo rojo/dorado, 2 líneas Impact: la de la palabra clave en caja amarilla (255,225,0) con texto negro; otra blanca con borde negro. Sin nombre de canal. JPG <2 MB.
- Antes de subir: ver y comparar con las de los canales top; si no está a la par, rehacer. `miniatura.escena` = imagen con rostros claros.

## 4. Publicación (YouTube API v3, `publicar.py`)
- SIEMPRE verificar el canal con `channels().list(mine=True)` antes de subir (una vez se subió al canal equivocado). Cuenta de marca: elegirla en el consentimiento.
- Sube privado; programar = privado + `publishAt` (UTC). Miniatura con `thumbnails.set`.
- Tras subir todo: `python publicar.py output/<prod> --enlazar` → link al largo en cada Short + playlist (idempotente, `playlist.json`). Reintenta ante 409/SERVICE_UNAVAILABLE.
- Manual (la API no puede): "Video relacionado" en S1 (cuando el largo sea público) y comentario fijado en cada pieza.
- Calendario base: domingo tarde el largo; Shorts 1 por día a la misma hora; S1 justo antes del largo como gancho. Ajustar con "Cuándo tus espectadores están en YouTube" tras 3-4 videos. Zona horaria del usuario (Santo Domingo, UTC-4).

## 5. Checklist de cierre de producción
1. Render + verificación. 2. Miniaturas comparadas con top. 3. Aprobación del usuario. 4. Subir privado + miniaturas. 5. Programar. 6. `--enlazar`. 7. Recordar pasos manuales. 8. Actualizar este playbook si se aprendió algo nuevo.
