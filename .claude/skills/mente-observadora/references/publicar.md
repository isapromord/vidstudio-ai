# Publicar (`publicar.py`)

- `python publicar.py output/<prod>` solo simula.
- `--subir` sube todo **en privado**. `--pieza S1` sube una sola pieza. La fecha `programar` sale de `copy/paquete.json` o de `--programar <ISO>`.
- **Canal:** La Mente Observadora = `UCXGyhNMxudnwj8-po90wldg`, que es una cuenta de marca. El script lo comprueba con `channels().list(mine=True)` y aborta si no coincide. En el consentimiento hay que elegir el canal de marca, no la cuenta personal ni Alveare.
- **Credenciales:** están en `~/.vidstudio/` y nunca se leen. Si el token caduca, `reporte.py` escribe `canales/reportes/ALERTA.json` y hay que pedirle al usuario que ejecute `python publicar.py x --autorizar`.
- **Calendario continuo** (decisión del usuario, 2026-12-02: "no esperar, publicar sin parar"): largo el día siguiente al último Short programado y luego S1–S7 uno al día, a las 22:00Z (18:00 locales; la hora es HIPÓTESIS y se ajusta con el informe). `--reprogramar` cambia la fecha de lo ya subido según `paquete.json`.
- **Enlazar** (obligatorio): `python publicar.py output/<prod> --enlazar`. Pone "▶ Análisis completo: <link>" en cada Short y crea la playlist. Es idempotente.
- **Pasos manuales para recordarle al usuario:**
  1. En Studio, en S1, poner el largo como "Video relacionado", cuando el largo ya sea público.
  2. Fijar un comentario con el link al largo en cada Short, y otro con la playlist en el largo.
