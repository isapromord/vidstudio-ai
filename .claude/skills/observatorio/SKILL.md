---
name: observatorio
description: Método fijo de investigación de canales y temas (panel fijo, mismas métricas, fichas por video, remake mejorado). Úsalo cuando el usuario pida investigar competencia, elegir tema, "qué funciona", comparar canales, o "observatorio".
---

# Observatorio — investigar siempre igual

Es un archivo markdown editable: si cambia el método, se edita aquí y se anota la fecha abajo.

## Reglas
1. No se cambia de panel en cada búsqueda. Se usa `canales/observatorio/panel.json`. Para añadir o quitar un canal hay que escribir el motivo en `cambios`.
2. Cada afirmación lleva su dato (vistas, fecha, fuente). Lo que no está comprobado se etiqueta HIPÓTESIS.
3. Una hipótesis se prueba primero como Short (barato). Deciden nuestras métricas (retención y CTR a los 3 días), no el estudio.

## Pasos
1. **Medir el panel** (semanal, o antes de elegir un tema): `python observatorio.py actualizar`
   - Genera `canales/observatorio/RESUMEN.md`: mediana, hits (≥3x la mediana) y tasa de hits por canal.
   - Guarda el snapshot fechado en `snapshots/` para comparar con semanas anteriores.
2. **Elegir tema:** que esté entre los hits de 2 o más canales distintos (demanda repetida, no suerte de un solo canal).
3. **Fichas:** `python observatorio.py ficha <id>` para el hit y 1–2 videos del mismo tema que fallaron. Cada ficha recoge stats, Most replayed, top comentarios, transcripción y gancho de 90 s.
4. **Análisis** en `canales/observatorio/temas/<tema>.md`:
   - Qué separa al ganador de los perdedores (gancho, duración, apertura).
   - Debilidades: valles del heatmap, quejas y peticiones en comentarios, promesa del título no cumplida, errores.
   - Qué conservar: lo que la gente cita en comentarios.
   - Nuestra versión mejorada (HIPÓTESIS) y una prueba barata.
   - Cautelas: tamaño de muestra, efecto canal.
5. Pasar al guion con el skill `mente-observadora-director`.

## Fuentes de apoyo
NexLev (`search_viral_videos_small_channels` para candidatos al panel, `youtube_channel_videos`) y vidIQ. Mantener la cadena de fuentes descrita en `canales/PLAYBOOK.md`.

## Historial del método
- 2026-11-23: creado. N=30 largos por canal, hit = 3x la mediana.
