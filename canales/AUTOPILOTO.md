# Piloto automático: ciclo semanal de La Mente Observadora (español)

Lo ejecuta la tarea programada de Claude los lunes. Cada run empieza sin memoria: **este archivo es la instrucción completa**.
Repo: `C:\Users\howar\Desktop\APPS\MIS APPS\vidstudio-ai`. Ejecutar Python siempre con `PYTHONIOENCODING=utf-8`.
El modo está en `canales/autopiloto.json`: `"supervisado"` pide aprobación del guion; `"automatico"` no la pide.

## Reglas que no se negocian
- No leer ni mostrar tokens (`~/.vidstudio/token*.json`), `.env` ni claves.
- Subir solo como **privado y programado**. Nunca publicar como público directamente.
- No inventar datos: cada decisión cita su número (informe, reglas, Observatorio). Lo no comprobado se marca HIPÓTESIS.
- Separar por canal. Este ciclo es solo para La Mente Observadora (español). Watchful está en pausa.
- Si algo falla y no se arregla con un reintento razonable: **PushNotification** con el problema y la solución, y parar. Nunca seguir a ciegas.

## Fases
1. **Alertas.** El informe ya lo generó Windows a las 08:00. Si no existe el de hoy en `canales/reportes/`, ejecutar `python reporte.py --no-interactivo`.
   Si existe `canales/reportes/ALERTA.json`, enviar una notificación con su `detalle` (p. ej. "Token caducado: ejecuta python publicar.py x --autorizar") y **parar**.
2. **Aprender.** Ejecutar `python aprendizaje.py actualizar --no-interactivo` y leer:
   - `canales/aprendizaje/reglas.md`;
   - el informe de hoy (`canales/reportes/<hoy>_la_mente_observadora.md`) y el de la semana anterior.
   Anotar qué funcionó y qué no en la producción anterior (vistas a 7 días frente a la mediana).
3. **Investigar con el skill `observatorio`.**
   - Ejecutar `python observatorio.py actualizar`.
   - Si existe `canales/observatorio/panel_es.json`, usar ese panel en español.
   - Buscar candidatos con NexLev `youtube_search` (lang es, último mes, por vistas).
   - Si NexLev o vidIQ fallan, seguir la cadena de fuentes de `canales/PLAYBOOK.md` §2b.
4. **Elegir el tema.**
   - Escribir `output/_temas/<hoy>/temas.json` (esquema en el skill `mente-observadora-director`) con 3 candidatos y evidencia real.
   - **Aplicar las reglas CONFIRMADAS** de `reglas.md`, por ejemplo el nombre del pensador en el título de los Shorts.
   - Excluir temas ya producidos (`output/*/guion/guion.json`).
   - Ejecutar `python director.py temas --fecha <hoy>` y luego `python director.py elegir 1 --fecha <hoy>`. Usar el número 1 salvo que una regla indique otro, y justificarlo.
5. **Guion.**
   - Escribir `guion/guion.json` según el skill `mente-observadora-director` y `canales/PLAYBOOK.md`: largo y 7 Shorts, original, sin escenas repetidas.
   - **Regla 80/20:** incluir `"prueba": {"variable": "<una sola variable>", "piezas": ["<pieza>"]}`. Elegir la HIPÓTESIS con mayor cociente de `reglas.md` que se pueda probar; por ejemplo, un largo de 10 min si "Largo de menos de 12 min" sigue siendo HIPÓTESIS.
   - Ejecutar `python director.py validate <carpeta>` y corregir hasta que pase.
6. **Aprobación (solo en modo `supervisado`).** Enviar la notificación "Guion listo: <tema>. Responde 'apruebo' en esta sesión (o dime qué cambiar)". **Esperar** la respuesta en esta sesión. No seguir sin un "apruebo".
   Después: `python director.py approve <carpeta> guiones` y `python director.py prompts <carpeta>`.
7. **Visuales SIN Flow (decisión del usuario, 2026-12-01).** Motor **Remotion**: las escenas son animaciones generadas en código. Es el método de las producciones de Watchful (`--engine remotion`, `script_dna.py plan`).
   - Ejecutar `python script_dna.py plan <carpeta> --hero-budget 8`, que crea `guion/scene_plan.json`. Solo las escenas hero (unas 15: 8 del largo y la 1.ª de cada Short) necesitan imagen; el resto es animación en código.
   - **Imágenes hero:** se toman de nuestra biblioteca propia (`output/*/imagenes/*.png`, unas 1,750 imágenes de bustos y escenas del canal).
     - Elegirlas **mirándolas** y según el `visual` de cada escena.
     - No repetir una imagen dentro de la misma producción.
     - Copiarlas a `imagenes/<ID>.png`. Las del largo en 16:9 y las de los Shorts en 9:16; recortar o reencuadrar con ffmpeg si hace falta.
   - **No usar Flow.**
   - Revisar `scene_plan.json` para que ningún texto por defecto de las plantillas quede fuera de tema o en inglés. Rellenar `headline`, `quote` {text, author, era} y `comparison` en español, porque la plantilla trae "MARCUS AURELIUS / MEDITATIONS" y "MANUFACTURED URGENCY". Los titulares deben ser cortos para que no se corten.
   - **Probar primero 1 Short** con `python director.py render <carpeta> --pieza S1 --engine remotion` y revisar sus fotogramas antes de renderizar el resto.
   - Ejecutar `python director.py approve <carpeta> imagenes`.
8. **Render.** Ejecutar `python director.py render <carpeta> --engine remotion` en segundo plano (30–40 min). Verificar:
   - duración (Shorts ≤55 s);
   - LUFS y true peak;
   - un fotograma de subtítulos de cada pieza;
   - las miniaturas, comparadas con las top del nicho (regla de `canales/PLAYBOOK.md`; si no están a la par, rehacerlas).
9. **Subir.** En `copy/paquete.json` poner `programar` en cada pieza:
   - el largo, el próximo martes a las 18:00 hora local (de momento HIPÓTESIS: la hora se ajusta según el informe);
   - los Shorts S1–S7, uno al día desde el miércoles a la misma hora.

   Después ejecutar `python publicar.py output/<carpeta> --subir` y luego `--enlazar`. Comprobar `publicado.json`.
10. **Cerrar.**
    - Ejecutar `python aprendizaje.py actualizar --no-interactivo` para registrar la producción.
    - Hacer commit de los archivos del ciclo, sin `output/` ni tokens, con `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
    - Enviar la notificación final: "<tema> programado (largo mar + 7 Shorts). Decisión: <regla aplicada y su dato>. Prueba: <variable>". Recordar al usuario los pasos manuales de Studio (video relacionado y comentario fijado).
