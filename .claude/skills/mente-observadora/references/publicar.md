# Publicar (`publicar.py`)

- `python publicar.py output/<prod>` solo simula.
- `--subir` sube todo **en privado**. `--pieza S1` sube una sola pieza. La fecha `programar` sale de `copy/paquete.json` o de `--programar <ISO>`.
- **Canal:** La Mente Observadora = `UCXGyhNMxudnwj8-po90wldg`, que es una cuenta de marca. El script lo comprueba con `channels().list(mine=True)` y aborta si no coincide. En el consentimiento hay que elegir el canal de marca, no la cuenta personal ni Alveare.
- **Credenciales:** están en `~/.vidstudio/` y nunca se leen. Si el token caduca, `reporte.py` escribe `canales/reportes/ALERTA.json` y hay que pedirle al usuario que ejecute `python publicar.py x --autorizar`.
- **Calendario continuo** (decisiones del usuario: 2026-12-02 "publicar sin parar"; 2026-12-09 "2 Shorts al día y 2 largos por semana"):
  - Shorts a las 18:00Z y 00:00Z; el largo en un hueco de 22:00Z; sin huecos libres (detalle en SKILL.md, paso 8).
  - **Por qué esas horas** (2026-12-09):
    - Audiencia por países (Analytics, 1-nov a 8-dic): México 33 %, EE. UU. 14 %, RD 13 %, Argentina 9 %, Colombia 8 %, España 8 %, Perú 5 %, Chile 5 %, Venezuela 4 %.
    - 00:00Z = 18:00 en México, 20:00 en RD, 21:00 en Argentina: antes del pico de la noche, en la franja donde publica la competencia (RSS de 8 canales del nicho: picos a las 00-03Z y a las 19-22Z).
    - 18:00Z = mediodía en México, tarde en el sur y noche en España.
    - Nuestros datos aún no distinguen horas: 22 de 28 Shorts salieron a las 22Z.
  - **Prueba:** cada informe compara las vistas a 7 días de los Shorts de 18Z con los de 00Z. Con 10 o más por franja, si una gana por más de 1.3x, la otra franja se mueve. En Studio (Audiencia → "Cuándo están tus espectadores en YouTube") confirmar las horas cuando Chrome tenga la cuenta del canal.
  - `--reprogramar` cambia la fecha de lo ya subido según `paquete.json`.
- **Enlazar** (obligatorio): `python publicar.py output/<prod> --enlazar`. Pone "▶ Análisis completo: <link>" en cada Short y crea la playlist. Es idempotente.
- **Pasos de Studio** (la API no puede fijar comentarios ni poner "Video relacionado", y el token no tiene `youtube.force-ssl`). Los hace Claude en Chrome (Claude in Chrome), **solo cuando cada pieza ya es pública**:
  1. En S1, poner el largo como "Video relacionado". El selector solo lista videos públicos, así que se hace el día que sale el largo.
  2. Fijar un comentario con el link al largo en cada Short, y otro con la playlist en el largo.
  - Antes de empezar, activar el canal en https://www.youtube.com/channel_switcher; al terminar, dejar el canal que estaba activo. Nunca escribir contraseñas.
  - Lo hecho se registra en `output/<prod>/studio_manual.json` para no repetirlo.
- **Lo que pone la API** (`publicar.py`, comprobar en `publicado.json` y con `--verificar` para las miniaturas):
  - privado + `publishAt`, `selfDeclaredMadeForKids=false`, contenido sintético declarado;
  - categoría 27 (Educación) e idioma `es`;
  - título, descripción con capítulos y créditos, tags, miniatura y playlist.
- **Lo que solo se puede hacer en Studio** (Chrome, con el video aún programado, el mismo día que se sube):
  1. **A/B de miniaturas** en el largo (`estilo.md`).
  2. **Pantalla final del largo:** Editor → End screen → plantilla "1 video + suscribirse", con "Best for viewer", en los últimos 20 s.
  3. Comprobar en la lista de contenido que ninguna pieza tenga una restricción ni un aviso de copyright.
  4. Comprobar que cada Short muestra su portada. Si sale un fotograma, repetir `thumbnails.set` cuando termine de procesarse (pasó el 2026-12-07 con los 7). Ahora lo detecta y lo corrige `--verificar --corregir`.
  - La A/B de un video programado aparece como "Ineligible: not public" hasta que sale: es normal.
