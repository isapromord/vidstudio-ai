# Piloto automático: ciclo semanal de La Mente Observadora (español)

Lo ejecuta la tarea programada de Claude los lunes y jueves (2 largos + 14 Shorts por semana), después del informe de Windows de las 08:00. Cada run empieza sin memoria.

**Instrucción completa:** seguir la skill `.claude/skills/mente-observadora/SKILL.md`, pasos 0 a 8, en orden y sin saltarse ninguno.
Leer sus `references/` cuando el paso lo indique.

- Modo en `canales/autopiloto.json`: `supervisado` = una sola pausa (el guion, paso 3); `automatico` = ninguna.
- Repo: `C:\Users\howar\Desktop\APPS\MIS APPS\vidstudio-ai`. Ejecutar Python siempre con `PYTHONIOENCODING=utf-8`.

## Reglas que no se negocian (repetidas a propósito)
- No leer ni mostrar tokens, `.env` ni claves.
- Subir solo como privado y programado; nunca público.
- Cada decisión cita su dato; lo no comprobado es HIPÓTESIS.
- Solo La Mente Observadora; Watchful está en pausa.
- Imágenes gratis: arte de dominio público (`buscar_arte.py`) y Z-Image local (`generar_imagenes.py`). **Nunca** Flow, vidIQ ni Gemini.
- Si algo falla tras un reintento razonable: PushNotification con el problema y la solución, y parar.
