---
name: mente-observadora
description: Produce y publica La Mente Observadora (canal en español, UCXGyhNMxudnwj8-po90wldg) de punta a punta con director.py — tema, guion, arte, render y subida programada. Úsalo dentro del repo vidstudio-ai cuando el usuario pida "produce X", "nuevo video", "director", "video largo + 7 shorts", "apruebo", el estado de una producción en output/, renderizar o publicar, y cuando el piloto automático del lunes ejecute el ciclo semanal. NO es para episodios de 28-60 min del STUDIO (skill la-mente-observadora) ni para Watchful (en pausa).
---

# La Mente Observadora — un solo camino

Cada semana: **1 largo 16:9 de 15-20 min + 7 Shorts 9:16 de 45-55 s**, todo en `output/<fecha>_<slug>/`.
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

**2. Tema.** Skill `observatorio` (`python observatorio.py actualizar`, panel `canales/observatorio/panel_es.json`).
Si NexLev o vidIQ fallan, cadena de fuentes de `canales/PLAYBOOK.md` §2b.
Escribir `output/_temas/<hoy>/temas.json` con 3 candidatos y evidencia real (esquema en `references/datos.md`). Excluir temas ya producidos.
`python director.py temas --fecha <hoy>` → `python director.py elegir 1 --fecha <hoy>` (otro número solo si una regla CONFIRMADA lo justifica).

**3. Guion.** Escribir `guion/guion.json` según `references/guion.md`, con:
- `"arte"` en cada escena hero que tenga una obra real;
- una sola `"prueba"` 80/20.

`python director.py validate <carpeta>` hasta que pase.
✋ **Supervisado:** notificar "Guion listo: <tema>. Responde 'apruebo'" y esperar. Después: `python director.py approve <carpeta> guiones`.

**4. Imágenes hero** (solo las de `scene_plan.json`; el resto es animación en código). Detalle en `references/visuales.md`.
```
python script_dna.py plan <carpeta> --hero-budget 8          # crea guion/scene_plan.json
python buscar_arte.py <carpeta>                              # arte de dominio público + créditos, ~5 s/imagen
C:\Users\howar\sd-local\Scripts\python.exe generar_imagenes.py <carpeta>   # Z-Image local, solo lo que falte, ~40 s/imagen
```
**Mirar** las imágenes en una hoja de contacto (ffmpeg `hstack`). Si una no encaja, cambiar su `arte`, o quitarlo y regenerar.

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
- Poner `programar` en `copy/paquete.json` **sin dejar días vacíos**: el largo sale el día siguiente al último Short ya programado (buscarlo en `output/*/copy/paquete.json` + `publicado.json`; si no hay ninguno, hoy), y S1-S7 uno al día a continuación, a las 22:00Z (18:00 locales). Si algo ya subido debe moverse: `python publicar.py output/<carpeta> --reprogramar`.
- `python publicar.py output/<carpeta> --subir`, luego `--enlazar`; comprobar `publicado.json`.
- `python aprendizaje.py actualizar --no-interactivo`.
- Commit sin `output/` ni tokens, con `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Notificar: "<tema> programado. Decisión: <regla y su dato>. Prueba: <variable>", más los pasos manuales de Studio.

## Comandos útiles
- `python director.py status <carpeta>`: inventario de lo que falta.
- `thumbs <carpeta>` y `copy <carpeta>`: regeneran miniaturas y copy por separado.
- `<carpeta>` acepta solo el nombre dentro de `output/`.
- `--placeholders` es **solo para pruebas técnicas**.
- La API de `main.py` (puerto 8585) expone lo mismo bajo `/api/produce`.
