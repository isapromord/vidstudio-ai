---
name: mente-observadora
description: Produce y publica La Mente Observadora (canal en español, UCXGyhNMxudnwj8-po90wldg) de punta a punta con director.py — tema, guion, arte, render y subida programada. Úsalo dentro del repo vidstudio-ai cuando el usuario pida "produce X", "nuevo video", "director", "video largo + 7 shorts", "apruebo", el estado de una producción en output/, renderizar o publicar, y cuando el piloto automático del lunes ejecute el ciclo semanal. NO es para episodios de 28-60 min del STUDIO (skill la-mente-observadora) ni para Watchful (en pausa).
---

# La Mente Observadora — un solo camino

Cada ciclo: **1 largo 16:9 de 15-20 min + 7 Shorts 9:16 de 45-55 s**, todo en `output/<fecha>_<slug>/`.
**Dos ciclos por semana (lunes y jueves) = 2 largos + 14 Shorts (2 al día).** Decisión del usuario del 2026-12-09.
**Objetivo único: videos con el máximo potencial viral.** El canal es de Claude y se lleva como dueño. No importa cuánto tarde cada video; importan la investigación, el tema, el gancho, la miniatura y los enlaces.
Repo `C:\Users\howar\Desktop\APPS\MIS APPS\vidstudio-ai`; Python siempre con `PYTHONIOENCODING=utf-8`.
Modo en `canales/autopiloto.json`: `supervisado` = **una sola pausa, el guion**; `automatico` = ninguna.

## Reglas que no se negocian
- No leer ni mostrar `.env`, claves ni tokens (`~/.vidstudio/token*.json`).
- Subir solo **privado y programado**; nunca público.
- Cada decisión cita su dato (informe, reglas, Observatorio). Lo no comprobado se etiqueta HIPÓTESIS.
- Solo este canal. Los informes llevan encabezado de canal; no mezclar con Watchful.
- Si algo falla y un reintento razonable no lo arregla: PushNotification con error exacto + arreglo propuesto, y **parar**.
- Imágenes: **nada de pago** (ni Flow, ni vidIQ, ni Gemini). Ver paso 4.
- Guion y escenas originales; ninguna escena visual se repite (lo comprueba `validate`).

## Pasos

**0. Comprobación.** Si existe `canales/reportes/ALERTA.json` → notificar su `detalle` y parar.
`nvidia-smi` y `ffmpeg -version` responden. Si no existe el informe de hoy en `canales/reportes/`: `python reporte.py --no-interactivo`.

**1. Datos.** `python aprendizaje.py actualizar --no-interactivo`. Leer `canales/aprendizaje/reglas.md` y el informe de hoy y el anterior.
Anotar qué funcionó en la producción previa (vistas a 7 días contra la mediana). → `references/datos.md`
**Miniaturas:**
- La API no da el resultado de la A/B. Hay que leerlo en Studio con Chrome: largo anterior → A/B Testing → la ganadora y su % de watch time.
- Guardarlo en `output/<prod>/ab_resultado.json` y anotar la idea y el estilo ganadores (lateral / franja + ilustración) en `canales/aprendizaje/reglas.md`.
- Con 3 resultados en la misma dirección, la regla pasa a CONFIRMADA y se actualiza `references/estilo.md`.
- Revisar también las top nuevas del panel fijo (snapshot del Observatorio de hoy) por si apareció otro patrón.
**Studio con Chrome (la API no da estos datos):**
- **Shorts, "Vistos frente a deslizados":** en cada Short de la producción anterior, anotar el % que se quedó (no deslizó) en `output/<prod>/shorts_deslizados.json` `{S1: 72, ...}` junto con su tipo de gancho. El gancho con mejor % a lo largo de las semanas pasa a regla (3 resultados iguales = CONFIRMADA). Sin cifras de referencia públicas fiables: compararnos con nosotros mismos.
- **Analytics → Investigación** ("Búsquedas de tus espectadores" y "Brechas de contenido"): copiar los términos en `output/_temas/<hoy>/studio_investigacion.md`. Una brecha de contenido del nicho vale como evidencia de tema igual que un outlier.

**2. Tema.** Skill `observatorio` (`python observatorio.py actualizar`, panel `canales/observatorio/panel_es.json`).
Si NexLev o vidIQ fallan, cadena de fuentes de `canales/PLAYBOOK.md` §2b.
**Investigación gratis, siempre:**
- `python investigar.py` → outliers en español de los últimos 30 días (multiplicador = vistas / mediana del canal), rivales del panel en español, autocompletado y Trends. Sale en `output/_temas/<hoy>/candidatos.json`. Usa el token del canal; ~2.500 unidades de cuota.
- `python comentarios.py` → lee los comentarios top de esos outliers (yt-dlp, sin cuota) y deja preguntas, peticiones y las palabras que usa el público en `output/_temas/<hoy>/comentarios.md`. Las preguntas con más likes son temas y ganchos ya pedidos; las palabras repetidas van al título.
- Leer los outliers con criterio: descartar falsos positivos (p. ej. "Marco Aurelio" Denegri, otro personaje; canales de 50 vistas de mediana inflan el multiplicador).
Escribir `output/_temas/<hoy>/temas.json` con 3 candidatos y evidencia real (esquema en `references/datos.md`). Excluir temas ya producidos.
**Temas aprobados por el usuario (estudio de canales nuevos, 2026-12-13), para probar y medir:**
- Alternar los largos de Maquiavelo con **relaciones vistas por Carl Jung** (público femenino: "A los hombres no les importa…", 662K en un canal de 61 días) y **"lo que nadie te dice después de los 50"** (edad, familia, respeto: 566K y 349K).
- Serie de Shorts **"Te están manipulando"**: cómo te manipulan las empresas, la publicidad o el trabajo, con historia real y fecha ("Te dieron dos días libres por un solo motivo", 1,4M; Influencia Mental: 121K subs en 67 días). 1 de cada 4 Shorts.
- Ganchos **"3 cosas… y la tercera…"** (promesa que obliga a quedarse: "Hay tres momentos en los que debes quedarte callado, y el tercero puede ahorrarte años de sufrimiento", 1,6M).
- El **primer recopilatorio** de 60-90 min ("para escuchar antes de dormir") se adelanta al próximo ciclo; luego, uno al mes.
**Criterio viral:** elegir por evidencia, nunca por intuición, en este orden:
1. **Outliers:** videos del panel o de canales pequeños (`nexlev search_viral_videos_small_channels`) con vistas mucho mayores que los suscriptores de su canal, en los últimos 90 días.
2. **Reglas CONFIRMADAS** del canal. Hoy son: Maquiavelo en el título (×2) y manipulación (×1.5).
3. **Promesa o amenaza directa hacia "tú"**, que se entienda en 3 segundos.

Cada candidato lleva el ID del outlier en el que se inspira, su multiplicador y, si existe, la pregunta del público (comentarios.md) o la brecha de Studio que lo respalda.
`python director.py temas --fecha <hoy>` → `python director.py elegir 1 --fecha <hoy>` (otro número solo si una regla CONFIRMADA lo justifica).

**3. Guion.** Escribir `guion/guion.json` según `references/guion.md`, con:
- `"estilo_visual"` del episodio (`pintura`, `grabado` o `rojo`), el mismo que la miniatura A;
- `"visuales": [..]` en las escenas largas, un prompt por cada ~6 s, con escenas distintas (no el mismo plano repetido);
- `"arte"` solo en las escenas que necesitan un retrato real;
- una sola `"prueba"` 80/20;
- **gancho viral:** los primeros 3 s del largo y de cada Short abren con la amenaza o la promesa, sin introducción. El largo hace una "promesa de lista" (p. ej. "la ley 7 es la más peligrosa") que retenga hasta el final;
- **cada Short termina** invitando al largo ("el análisis completo, en el video enlazado").
- **Rotación entre videos** (`references/guion.md`, contra la desmonetización por contenido repetitivo): apertura, molde de título y estilo de miniatura distintos de los videos anteriores; campo `"aporte"` obligatorio.
- **5 tipos de gancho** (detalle en `references/guion.md`): escribir 2-3 opciones de gancho de tipo distinto para el largo y elegir la de menor riesgo de abandono. En los 7 Shorts, repartir al menos 3 tipos y anotar el tipo en `"gancho_tipo"` de la primera escena de cada Short, para medirlo con los deslizados.
- **Shorts en bucle:** la última frase enlaza con la primera, para que la repetición se sienta continua (más vistas por usuario).

`python director.py validate <carpeta>` hasta que pase.
✋ **Supervisado:** notificar "Guion listo: <tema>. Responde 'apruebo'" y esperar. Después: `python director.py approve <carpeta> guiones`.

**4. Ilustraciones** (una por cada ~6 s de narración, desde 2026-12-13). Detalle en `references/visuales.md`.
```
python script_dna.py plan <carpeta>                          # crea guion/scene_plan.json con imagenes_plan
python buscar_arte.py <carpeta>                              # arte de dominio público + créditos, ~5 s/imagen
C:\Users\howar\sd-local\Scripts\python.exe generar_imagenes.py <carpeta>   # Z-Image local, solo lo que falte, ~30 s/imagen (~1,5 h)
```
**Mirar** las imágenes en una hoja de contacto (ffmpeg `hstack`). Si una no encaja, cambiar su `arte`, o quitarlo y regenerar.

**4b. Miniaturas (la pieza MÁS importante, exigencia del usuario) — antes del render**, para que el fotograma 0 de cada Short ya lleve su portada:
escribir `largo/miniaturas_ia.json` (3 variantes del largo: `grabado`, `calido`, `rojo`, cada una con una idea distinta; y una `estatua` por Short) y ejecutar
`C:\Users\howar\sd-local\Scripts\python.exe miniaturas_ia.py <carpeta>`. **Mirar** `largo/miniaturas_ia_hoja.jpg` junto a las top del nicho. Reglas y ejemplos en `references/estilo.md`. `director.py thumbs` ya no pisa las que salen de aquí.

**5. Textos de las escenas de código.** `script_dna` corta el `headline` a media frase y los arquetipos traen textos en inglés. En `scene_plan.json`, escribir en español, con titulares de 2 a 5 palabras:
- `headline` en todas;
- `comparison` {leftTitle, rightTitle, leftItems, rightItems} en weak_vs_stoic_matrix;
- `duel` {left, right} en machiavelli_stoic_duel;
- `status` {before, after} en tactic_diagram_svg;
- `quote` {text, author, era} en kinetic_quote;
- `scale` {leftLabel, rightLabel, verdict} en psychological_scale;
- `archive` {location} en historical_archive;
- `subheadline` en stoic_command_cta.

**6. Prueba de 60 s.** `python director.py render <carpeta> --pieza S1 --engine remotion`.
Revisar 4 fotogramas, duración ≤55 s y LUFS. Si algo falla, arreglarlo **antes** del render completo.
Después: `python director.py approve <carpeta> imagenes`.

**7. Render completo** en segundo plano (30-40 min): `python director.py render <carpeta> --engine remotion`.
Verificar en cada pieza:
- la duración;
- LUFS y true peak (`ffmpeg -af loudnorm=print_format=summary`);
- un fotograma con subtítulos;
- la miniatura, comparada con las top del nicho (si no está a la par, rehacerla);
- que `copy/<pieza>.md` incluya los créditos de imágenes.

→ `references/estilo.md`

**8. Subir y cerrar.** → `references/publicar.md`
- **Calendario continuo.** Poner `programar` en `copy/paquete.json` sin dejar huecos libres:
  - **Huecos:** Shorts a las **18:00Z y 00:00Z** (14:00 y 20:00 en RD, 12:00 y 18:00 en México; 2 al día. HIPÓTESIS del 2026-12-09, ver `references/publicar.md`). El largo ocupa un hueco de **22:00Z**.
  - **Orden:** buscar el último hueco ocupado en `output/*/copy/paquete.json` + `publicado.json`. Si no hay ninguno, el próximo hueco desde ahora. El largo va en el siguiente hueco de 22:00Z, y S1–S7 en los huecos libres que siguen.
  - **Mover lo ya subido:** `python publicar.py output/<carpeta> --reprogramar`.
- **Enlazar siempre** (obligatorio, para que el tráfico pase de un video a otro):
  - `--enlazar`: cada Short apunta a su largo, y todos los videos quedan en la playlist;
  - en la descripción del largo, "▶ Video anterior: <link del largo anterior>" antes de subir;
  - pantalla final y comentarios fijados vía la tarea de Studio.
- `python publicar.py output/<carpeta> --subir`, luego `--enlazar`; comprobar `publicado.json`.
- **Verificar miniaturas (obligatorio, exigencia del usuario del 2026-12-09):** ya ha pasado que se suban videos sin miniatura o con la equivocada.
  - Ejecutar `python publicar.py output/<carpeta> --verificar --corregir`. Compara la miniatura que sirve YouTube en cada video (portada vertical en los Shorts) con su archivo local, y vuelve a subir la que no coincida.
  - **Mirar** `output/<carpeta>/verificacion_miniaturas.jpg` (local a la izquierda, YouTube a la derecha).
  - Si sigue saliendo `FALLAN`: PushNotification con las piezas, y parar.
  - En el largo, comprobar en Studio que la A/B tiene sus 3 variantes.
- `python aprendizaje.py actualizar --no-interactivo`.
- `python estado.py`: rehace `canales/ESTADO.md`, el panel único de pendientes que mira el usuario.
- Commit sin `output/` ni tokens, con `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Notificar: "<tema> programado. Decisión: <regla y su dato>. Prueba: <variable>", más los pasos manuales de Studio.

## Idioma, listas temáticas y comunidad (decisiones del usuario, 2026-12-10)
- **No doblar ni traducir títulos al inglés.** El texto en pantalla (subtítulos karaoke, titulares, citas) va grabado en español: audio o título en inglés sobre eso da mala experiencia y mala retención (no hay casos de éxito así). Si algún día se quiere público en inglés, se hace un video en inglés completo para Watchful; `legacy/doblar.py` sirve de base.
- **Idioma:** todo video lleva `defaultLanguage=es` y `defaultAudioLanguage=es` (el 2026-12-10 había 35 de 42 marcados como inglés; corregido y fijado en Studio > Configuración > Valores de subida).
- **Listas temáticas:** además de la playlist de la producción, añadir cada pieza a su lista temática de `canales/listas_tematicas.json`. La pestaña Inicio muestra tráiler (Maquiavelo vs Séneca), destacado para suscriptores (último largo) y la lista de largos de Maquiavelo; cambiar el destacado al publicar cada largo nuevo.
- **Comunidad (permiso del usuario 2026-12-10): 3 publicaciones por semana, programadas, a las 23:00 UTC.** En cada ciclo del lunes Claude escribe `output/<prod>/comunidad/publicaciones.json` (esquema en `comunidad.py`), genera las tarjetas con `python comunidad.py output/<prod>` (mirarlas antes) y las programa en YouTube con Chrome (Crear > Publicación > Programar; la API no permite publicaciones). Rotación:
  1. **Avance** (día después del largo): texto con el gancho del largo + enlace, con el video adjunto.
  2. **Encuesta de dilema** (2 días después): situación cotidiana del tema del largo, 4 opciones; los resultados alimentan los próximos temas.
  3. **Tarjeta de cita** (lunes siguiente): frase REAL y verificable con fuente (obra y autor), retrato de dominio público, pregunta para comentar.
  Alternativas cuando convenga: "tú eliges el próximo video" (encuesta con 3 temas de la investigación), quiz "¿quién lo dijo?", "¿te ha pasado?". Sin enlaces externos ni pedir nada más que comentar o votar. El informe semanal anota los votos y comentarios de cada publicación.

## Recopilatorio mensual (decisión del usuario, 2026-12-10; estilo ilustrado desde 2026-12-13)
El primer ciclo de cada mes añade un **recopilatorio de 60-90 min** ("para escuchar antes de dormir") sobre el tema más fuerte (hoy: "Todas las leyes de Maquiavelo…"). El primero se adelanta al próximo ciclo.
- **Se monta como una producción nueva, con el estilo ilustrado** (exigencia del usuario: nada de las plantillas antiguas). No se pegan escenas ya renderizadas de los largos anteriores: esos usaban las plantillas repetidas.
  1. `guion.json` con la narración de los largos anteriores del tema, reordenada y conectada: intro nueva de 60-90 s con gancho, transiciones nuevas entre leyes, capítulos por ley y cierre nuevo. Se vuelve a locutar entera.
  2. `"estilo_visual"` igual al de la miniatura A, `"visuales"` en las escenas largas y `"seg_por_imagen": 8` (una ilustración cada ~8 s: ~600 imágenes en 80 min, unas 5 h en el PC; lo corre el piloto en segundo plano).
  3. Mismo flujo que un largo: `script_dna.py plan` → `generar_imagenes.py` → hoja de contacto → render.
- Miniatura y título propios (3 variantes A/B con `miniaturas_ia.py`, como cualquier largo). Va al hueco de largo del ciclo, sin quitar el largo nuevo de la semana siguiente.
- Enlaza en la descripción y en la pantalla final a los largos originales. Avisa en el informe cuántas horas de visualización sumó a 7 y 28 días: es la palanca para las 4.000/8.000 h.
- Evitar el "contenido reutilizado" de YouTube: aporta estructura nueva (orden, intro, conexiones entre leyes), imágenes nuevas y voz nueva; nunca un pegado sin cambios.

## Comandos útiles
- `python estado.py`: panel de pendientes (`canales/ESTADO.md`). Responde a "¿cómo va?" leyéndolo primero.
- `python director.py status <carpeta>`: inventario de lo que falta.
- `thumbs <carpeta>` y `copy <carpeta>`: regeneran miniaturas y copy por separado.
- `<carpeta>` acepta solo el nombre dentro de `output/`.
- `--placeholders` es **solo para pruebas técnicas**.
- La API de `main.py` (puerto 8585) expone lo mismo bajo `/api/produce`.
