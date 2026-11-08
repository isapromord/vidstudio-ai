---
name: analizar-referencia
description: Estudio COMPLETO de un video de referencia (visual + audio real) antes de copiar su estilo. Úsalo cuando el usuario diga "estudia/analiza/copia" un video o canal exitoso.
---

# Analizar referencia (completo, nunca a medias)

Regla del usuario: si pide estudiar algo, se estudia TODO (imagen, texto en pantalla, ritmo, audio real). Autorizado de forma permanente descargar el audio solo para análisis.

1. **Datos**: vidIQ/ yt-dlp metadata (vistas, duración, capítulos). Cuidar créditos vidIQ (video_watch = 25).
2. **Audio** (carpeta temporal del scratchpad, nunca en output/):
   `python -m yt_dlp -x --audio-format mp3 -o ref.%(ext)s URL` → `ffmpeg -i ref.mp3 -ac 1 -ar 22050 ref.wav`
   - Sonoridad: `ffmpeg -i ref.mp3 -af ebur128=peak=true -f null -` (LUFS, LRA, pico).
   - Bandas (sub/bajo/medios/agudos) con numpy+scipy; perfil de nivel cada 30 s.
   - Música sola: analizar los fotogramas más silenciosos (pausas de voz) → nivel y notas graves.
   - Impactos graves y whooshes: saltos de energía en sub-banda y banda 3–9 kHz.
3. **Visual**: fotogramas cada N s (cortes, tipografía, colores, efectos), tiempos de títulos.
4. **Comparar** con nuestro render (mismos medidores) y listar diferencias.
5. **Reportar** al usuario en español corto; aplicar solo lo aprobado. Cambios de guion requieren aprobación.

Referencia 2.5M vistas (FrnvSaw9qSY, 9:31): -10.1 LUFS, LRA 3.2; música ~20 dB bajo la voz, drone grave 51–89 Hz + 129 Hz + ~441 Hz, sin ritmo/beat; capítulos con título rojo/blanco + whoosh.
