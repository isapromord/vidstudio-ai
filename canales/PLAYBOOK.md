# Playbook universal de producción (válido para CUALQUIER canal/tema)

Lo aprendido, separado de lo propio de cada canal. Perfil del canal: `canales/<canal>.md`. Para un canal nuevo: copiar `canales/_plantilla.md`, rellenarlo y pasar `--canal <ID>` a `publicar.py`.

## 1. Principios (del usuario)
- Imitar lo que funciona: estudiar los videos/canales con MÁS VISTAS del nicho (no seguidores): arquitectura, ritmo, música, subtítulos, miniaturas. Análisis completo, incluido audio real (skill `analizar-referencia`).
- Cambios de guion solo con aprobación. Nada público ni gasto de créditos sin aprobación en las pausas.
- Respaldo antes de modificar archivos existentes; no borrar fuera de `output/`; errores: texto exacto, sin adivinar.

## 2. Producción (formato)
- 1 largo 16:9 de 15-20 min (2.200-2.800 palabras, 8-10 leyes de ~2 min; 8-12 min rinde menos en el nicho; cortes ~5.5 s) + 7 Shorts 9:16 (45-55 s, cortes ~2.2 s), 1 Short al día durante la semana. `N_SHORTS` en `director.py` controla la cantidad. Ninguna escena visual repetida entre piezas.
- Shorts: cada uno de una ley DISTINTA del largo, texto y visuales nuevos (no recortes). 5 escenas: hook, diagnóstico, diagnóstico, contraste ("el débil… / la mente observadora…"), cta "Guarda esto". 100-130 palabras; 105-118 dan ~44-49 s. Visuales en inglés que empiezan por "Vertical frame:". Título termina en `#estoicismo`; 5 tags; hashtags `#shorts` + 2.
- Frecuencia: los canales del nicho publican de ~1 a ~7 Shorts/día (RSS, nov 2026) y más volumen NO garantiza vistas; el usuario eligió 7 por producción. Medir gratis con los RSS `youtube.com/feeds/videos.xml?channel_id=`.
- Gancho con AVANCE en el inicio y pago en el cierre. Subtítulos amarillos con borde, títulos de capítulo en caja roja, música oscura sin ritmo, boom de apertura y whoosh por capítulo.
- Pausas: largo 0.8 s/escena (cola 1.5); Shorts 0.3 s (cola 0.5) para ≤55 s.
- Audio: loudnorm de una pasada da -15.5/-16 LUFS (aceptado); dos pasadas llegarían a -14.
- Subtítulos: Whisper omite tildes → `corregir_con_guion`. Cuidado con `sed` sobre regex.
- Render completo (largo + 7 Shorts) ~30-40 min, en segundo plano. Verificar siempre duración, LUFS, un fotograma de subtítulos y de título.

## 2b. Cadena de fuentes de investigación (con cambio automático)
Regla: por cada tarea se prueba la fuente 1; si devuelve `rate_limited`, `access_denied`, 0 créditos, error o resultado vacío, se pasa SIN preguntar a la siguiente y se anota qué fuente dio cada evidencia (`fuentes` en `temas.json`). La evidencia es siempre real, nunca inventada. Si una fuente falla, no reintentar más de una vez.

| Tarea | 1ª | 2ª | 3ª | Último recurso |
|---|---|---|---|---|
| Outliers largo/Shorts (qué temas funcionan) | NexLev `faceless_outliers_videos` (`languages:["spanish"]`, `videoType` long/shorts) | vidIQ `outliers` | NexLev `search_viral_videos_small_channels` / `youtube_search` | RSS de canales top + WebSearch |
| Nichos y canales a copiar | NexLev `search_niche_finder_channels` (+`get_similar_channels`) | vidIQ `similar_channels` / `channel_search` | NexLev `youtube_search type=channel` | WebSearch |
| Demanda de keyword (volumen/competencia) | vidIQ `keyword_research` | NexLev `search_youtube_suggested_videos` + `googleTrendsKeyword` | Google Trends (web, Chrome) | autocompletado de YouTube |
| Transcripción/estructura de un top | NexLev `get_video_transcript` | vidIQ `video_transcript` | Whisper local sobre audio descargado (skill `analizar-referencia`) | — |
| Miniaturas top | NexLev `get_similar_thumbnails` | vidIQ `similar_thumbnails` / `title_thumbnail_wins` | `youtube_search` + ver imagen | — |
| Analítica del canal propio | NexLev `get_my_*` | YouTube Studio en Chrome | YouTube Data API v3 (`YOUTUBE_API_KEY` del usuario) | RSS propio |
| Estacionalidad/tendencia | Google Trends (Chrome) | vidIQ `trending_videos` | NexLev `latest_discovered_faceless_niches` | — |

Estado conocido: NexLev conectado (OAuth, cuotas por herramienta y 24 h); vidIQ sin créditos hasta 2026-12-05 (comprobar con `vidiq_balance`, 0 = saltar); el resto, gratis. Cuotas: ~10 consultas NexLev por PAUSA 0 bastan (outliers largo, Shorts, nichos, 2-3 transcripciones, miniaturas).

## 3. Miniaturas (estándar v2, verificado con estudio de canales ≥1M vistas)
- **PROHIBIDO** usar cajas rectangulares amarillas planas (`(255,225,0)`) tapando rostros o el centro de la escena (0/8 outliers millonarios del nicho las usan).
- **16:9 (Largo):** banda negra editorial superior (~22%) con tipografía gigante limpia (palabra clave en rojo/oro + resto blanco) y el 78% inferior libre con duelo rojo/dorado luminoso (degradado suave sin corte vertical duro).
- **9:16 (Shorts):** franja negra ahumada suave en zona segura (`y >= 480`, `size <= 152`, márgenes laterales >= 90px) con tipografía blanca + oro sin caja. Sin nombre de canal. JPG <2 MB.
- Antes de subir: ver y comparar con las de los canales top; si no está a la par, rehacer. `miniatura.escena` = imagen con rostros claros. Ejecutar `director.py thumbs` ANTES de `director.py render` para que `frame 0` del Short lleve ya el diseño v2.

## 4. Publicación (YouTube API v3, `publicar.py`)
- SIEMPRE verificar el canal con `channels().list(mine=True)` antes de subir (una vez se subió al canal equivocado). Cuenta de marca: elegirla en el consentimiento.
- Sube privado; programar = privado + `publishAt` (UTC). Miniatura con `thumbnails.set` **como máximo UNA vez por video** (evitar `HTTP 429`).
- Tras subir todo: `python publicar.py output/<prod> --enlazar` → link al largo en cada Short + playlist (idempotente, `playlist.json`). Reintenta ante 409/SERVICE_UNAVAILABLE.
- Manual (la API no puede): "Video relacionado" en cada Short apuntando al video largo (cuando sea público) y comentario fijado en cada pieza.
- **Calendario base (zona horaria del usuario: Santo Domingo, UTC-4):**
  - **NUNCA** publicar/programar Shorts a la misma hora que el video largo; escalonar 1 Short por día empezando al día siguiente.
  - **Canales en inglés (audiencia US/UK/EU — estudio empírico 2026-11-22, `n=126` ≥1M, $\chi^2=56.98$):** Shorts a las **`09:00 UTC-4`** (`13:00Z` / `08:00 EST`) y videos largos entre **`10:00–11:00 UTC-4`** (`14:00–15:00Z` / `09:00–10:00 EST`). Evitar `18:00–20:59 UTC-4` (peor franja del día: 2.4% largos, 4.7% Shorts).
  - **Ajuste posterior:** afinar con "Cuándo tus espectadores están en YouTube" tras 3–4 videos.

## 5. Checklist de cierre de producción
1. Render + verificación. 2. Miniaturas comparadas con top. 3. Aprobación del usuario. 4. Subir privado + miniaturas. 5. Programar. 6. `--enlazar`. 7. Recordar pasos manuales. 8. Actualizar este playbook si se aprendió algo nuevo.
