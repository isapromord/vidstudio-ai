---
name: mente-observadora-director
description: Director de producción de VidStudio para La Mente Observadora. Úsalo cuando el usuario pida, dentro del repo vidstudio-ai, una producción completa a partir de un tema ("produce X", "director", "orden de producción", "video largo + 7 shorts"), aprobar una pausa ("apruebo guiones", "apruebo imágenes"), revisar el estado de una producción en output/, o renderizar con director.py. NO es para el flujo de episodios largos de 28-60 min del STUDIO (ese es el skill la-mente-observadora).
---

# Director — La Mente Observadora (VidStudio)

> **Estructura del conocimiento:** lo universal (válido para cualquier canal/tema) está en `canales/PLAYBOOK.md`; lo propio de cada canal en `canales/<canal>.md` (plantilla `canales/_plantilla.md`). Este skill = flujo + lo específico de La Mente Observadora. Si se aprende algo nuevo, actualizar el playbook (universal) o el perfil (propio). Para otro canal: crear su perfil y pasar `--canal <ID>` a `publicar.py`.

A partir de un tema, `director.py` produce un **video largo 16:9 de 15-20 min**, **7 Shorts 9:16 de 45-55 s** (1 al día durante una semana), las miniaturas y el copy (títulos, descripción, tags, hashtags y capítulos). Todo queda en `output/<fecha>_<slug>/` para revisión. **Nunca se publica** desde aquí.

## Reglas que no se negocian

- No leer ni mostrar `.env`, claves API ni tokens. Si hacen falta, pedir al usuario que los configure.
- No gastar créditos de Flow ni publicar nada sin aprobación explícita del usuario en las pausas.
- No borrar archivos fuera de `output/`, y hacer commit o copia antes de modificar archivos existentes de VidStudio.
- Si algo falla, dar el error exacto y proponer el arreglo. No adivinar.
- Los guiones y las escenas son originales y **ninguna escena visual se repite** entre el largo y los Shorts. `validate` lo comprueba.

## Identidad (de `brands_db.json` → `la_mente_observadora`)

- **Tono:** solemne, frío y analítico. Segunda persona ("tú"), frases cortas, español neutro.
- **Temas:** estoicismo, psicología defensiva y límites.
- **Personaje:** busto romano estoico de piedra. Los prompts de Flow salen de `flow_rules`.
- **Paleta:** #0B0C10, #E5C158, #66FCF1, #EAEAEA.
- **Voz:** es-US-AlonsoNeural, rate -7 %, pitch -4 Hz.

## Flujo (orden y pausas)

```
# PAUSA 0 — elegir tema (automático)
# → investigar siguiendo la CADENA DE FUENTES de canales/PLAYBOOK.md §2b (NexLev → vidIQ → Trends/Studio/API → RSS/web;
#   salta sola a la siguiente ante rate_limited/access_denied/0 créditos/vacío; anotar la fuente de cada evidencia)
#   (outliers largo + Shorts en español, keyword demanda) y escribir output/_temas/<fecha>/temas.json (esquema abajo)
python director.py temas [--fecha F]               # puntúa, ordena y escribe TEMAS.md
✋ PAUSA 0: el usuario elige un número
python director.py elegir <n> [--fecha F]          # = new + guion/tema.json con el ángulo y los ganchos
python director.py new "<tema>"                    # (alternativa manual) crea output/<fecha>_<slug>/
# → investigar el tema y escribir guion/guion.json (esquema abajo)
python director.py validate <carpeta>              # escribe guion/GUION.md
✋ PAUSA 1: el usuario lee GUION.md y aprueba
python director.py approve <carpeta> guiones
python director.py prompts <carpeta>               # flow/HOJA_FLOW.md + prompts.json
# el usuario genera en Flow (modo manual) y deja:
#   imagenes/<ID>.png, <ID>_2.png ...  (varios planos por escena; Ken Burns alterno)
#   clips/<ID>_a.mp4, <ID>_b.mp4 ...   (opcionales; tienen prioridad sobre las imágenes)
# ritmo: ASL 5.5 s en 16:9 y 2.2 s en 9:16; subtítulos con banner de gancho y tarjetas de capítulo.
# sin ondas de sonido (los canales exitosos del nicho no las usan).
python director.py status <carpeta>                # inventario de lo que falta
✋ PAUSA 2: el usuario aprueba las imágenes clave
python director.py approve <carpeta> imagenes
python director.py render <carpeta> [--pieza largo|S1..S7]   # en background si es largo
# → render: voz, subtítulos, música, montaje, miniaturas, copy y REVISION.md
```

- `<carpeta>` admite el nombre dentro de `output/` (p. ej. `2026-11-06_la-envidia`).
- Usar `--placeholders` **solo para pruebas técnicas**. Rellena las escenas que no tienen material con un loop.
- `thumbs` y `copy` se pueden regenerar por separado.
- La API HTTP (main.py, puerto 8585) expone lo mismo:
  - `POST /api/produce {tema}` y `GET /api/produce[/{slug}]`.
  - `POST /api/produce/{slug}/validate | prompts | approve {etapa} | render {pieza, placeholders}`.
  - El render corre en background y se sigue con `/api/task/{id}`.

## Esquema de `output/_temas/<fecha>/temas.json` (PAUSA 0)

```json
{"resumen": "patrones observados",
 "temas": [{"tema": "…", "angulo": "…", "titulo_gancho": "…", "miniatura_texto": "…",
            "por_que": "…", "shorts": ["7 ganchos"],
            "evidencia": [{"titulo": "…", "canal": "…", "vistas": 0, "multiplicador": 0, "url": "…"}],
            "keywords": [{"kw": "…", "volumen": 0, "competencia": 0}], "riesgos": "…",
            "puntuacion": {"curiosidad": 1-5, "demanda": 1-5, "emocion": 1-5,
                           "brecha": 1-5, "shorts": 1-5, "marca": 1-5}}]}
```

Pesos (sobre 100): curiosidad 25, demanda 25, emoción 15, brecha 15, shorts 10, marca 10. Los temas ya producidos se marcan y van al final. La evidencia debe ser real (vidIQ), nunca inventada.

## Esquema de `guion/guion.json`

```json
{
  "tema": "…",
  "largo": {
    "titulo_opciones": ["5 opciones"], "titulo": "≤100 caracteres",
    "descripcion": "2 primeras líneas con la keyword principal…",
    "tags": ["15-20"], "hashtags": ["#3 oficiales"],
    "miniatura": {"texto": "2-5 PALABRAS", "palabra": "clave (caja amarilla)", "escena": "L03 (fondo; en duelo, imagen con 2 rostros)", "duelo": true},
    "escenas": [{"id": "L01", "fase": "hook|ley|cierre", "capitulo": "solo al iniciar capítulo",
                 "narracion": "texto narrado", "visual": "descripción visual única, en inglés"}]
  },
  "shorts": [{"id": "S1", "titulo": "…", "descripcion": "…", "tags": [], "hashtags": ["#shorts", "…"],
              "miniatura": {"texto": "…", "palabra": "…"},
              "escenas": [{"id": "S1_01", "fase": "hook|diagnostico|contraste|cta", "narracion": "…", "visual": "…"}]}]
}
```

**Largo:** 2.200-2.800 palabras (15-20 min; el rango 8-12 min rinde menos en el nicho) en 4 fases:

1. Hook de retención (0:00-1:15).
2. 8-10 leyes, de unos 2 min cada una y con un microgancho al final de cada una.
3. Cierre estoico.
4. Llamado a guardar y suscribirse.

Debe tener al menos 3 capítulos, y la primera escena lleva `capitulo`. Una escena dura entre 8 y 25 s de narración, unas 20-60 palabras.

**Shorts:** 7 Shorts de 100-130 palabras cada uno. Cada uno sale de una ley distinta del largo, pero con **texto y escenas nuevas**, no recortadas del largo. La estructura es:

1. Hook de 3 s.
2. Diagnóstico.
3. Contraste ("el débil reacciona / la mente observadora…").
4. Cierre pidiendo guardar.

**IDs:** `L01…` para el largo y `S1_01…` para los Shorts. Deben ser únicos. Cada `visual` debe ser distinto de todos los demás.

## Salidas para revisión

Cada producción deja estos archivos en su carpeta:

- `largo/largo_16x9.mp4` y `largo/largo_miniatura.jpg`.
- `shorts/S1_9x16.mp4` a `S7_9x16.mp4`, cada uno con su miniatura.
- `.srt`, `copy/<pieza>.md` y `copy/paquete.json`.
- `REVISION.md`, la checklist para el usuario.
- `manifest.json`, con el estado de cada etapa. Es reanudable.

Antes de entregar, revisar visualmente:

- un fotograma de cada pieza, para ver los subtítulos;
- las miniaturas.

## Miniaturas (patrón de los canales top; no inventar estilo)

Verificado con vidIQ contra los canales con más vistas del nicho. `crear_miniatura` ya lo aplica:
- Rostros/bustos enormes y colores saturados. **Duelo** (`"duelo": true`, 16:9): imagen con dos rostros enfrentados, mitad izquierda roja y derecha dorada.
- 2 líneas de gancho en Impact: la línea con la palabra clave (`palabra`) va en **caja amarilla con texto negro**; la otra en blanco con borde negro. Orden natural de lectura.
- **Sin nombre de canal.** Degradado oscuro solo para legibilidad. JPG < 2 MB.
- `miniatura.escena` debe ser una imagen con rostro/s claros (para duelo, dos bustos en una sola imagen).
- **Antes de publicar:** ver la miniatura y compararla con las de los canales top; si no está a la par, rehacerla. Nunca subirla sin esa comparación.

## Publicación (paso aparte)

Solo cuando el usuario diga **"publicar"**. Usa `publicar.py` (raíz del repo): `python publicar.py output/<prod>` simula; `--subir` sube **todo como privado** (`--pieza S1`, `--programar <ISO>` solo para el largo). Registra `publicado.json`.
- Credenciales fuera del repo (`~/.vidstudio/client_secret.json`, `token.json`). Nunca leer ni mostrar su contenido.
- **Canal correcto:** La Mente Observadora = `UCXGyhNMxudnwj8-po90wldg` (cuenta de marca). El script fuerza el selector de cuenta y verifica con `channels().list(mine=True)`; si no coincide, aborta. En el consentimiento hay que elegir el canal de marca, no el personal ni Alveare.
- Aplica la miniatura con `thumbnails.set`. Nunca publica como público.

## Ajustes de render aprendidos (producción Maquiavelo vs Estoicos, 2026-11)

Ya están en `director.py`; no reinventarlos. Respaldos en `.backup/`.

- **Estilo copiado del video de 2.5M (`FrnvSaw9qSY`):** subtítulos amarillos con borde, cortes rápidos de 2.5-3.5 s, títulos de capítulo en caja roja `&H001414C8` con Impact blanco 92, música oscura sin ritmo, whoosh al inicio y en cada capítulo del 16:9, boom de apertura.
- **Audio:** voz + `assets/bg_dark.mp3` (bucle, unos 20 dB bajo la voz) + `sfx_boom.mp3` + `sfx_whoosh.mp3`. Mezcla con `amix ... normalize=0,loudnorm=I=-14:TP=-1.5:LRA=7`. Loudnorm de una pasada se queda corto: resulta -15.5 a -16 LUFS. Para llegar a -14 hace falta dos pasadas (pendiente, el usuario aceptó dejarlo así). Referencia: -10.1 LUFS.
- **Pausas:** largo 0.8 s entre escenas y cola 1.5 s. **Shorts** 0.3 s y cola 0.5 s (en `voz_escenas`, según `pid` que empieza por "S"), para quedar ≤55 s sin tocar el guion. Con 105-114 palabras salen 50-54 s.
- **Acentos en subtítulos:** Whisper omite tildes (TU por TÚ). `corregir_con_guion` toma la grafía del guion en las palabras iguales. Cuidado con `sed` sobre regex: una vez dañó `[^a-z0-9ñ]` y rompió el alineado en `_norm_pal`, `slug` y otra función. Tras editar, probar `corregir_con_guion(["SI TU ERES"],"Si tú eres")`.
- **AVANCE en el gancho (L01) y su pago en el cierre (L26):** replica la técnica de la referencia. Los guiones se cambian solo con aprobación del usuario.
- **Verificación obligatoria tras renderizar:** duración de cada pieza (Shorts ≤55 s), LUFS/true peak con `ffmpeg -af loudnorm=print_format=summary`, un fotograma de subtítulos y de título, y recordar al usuario que no se ha escuchado.
- **Render completo** (largo + 7 Shorts) tarda unos 30-40 min: lanzarlo en segundo plano.

### Enlazar Shorts con el largo (obligatorio en cada producción)
Tras subir todas las piezas: `python publicar.py output/<produccion> --enlazar` (antepone "▶ Análisis completo: <link largo>" a la descripción de cada Short y crea/llena la playlist con largo + Shorts; idempotente, guarda `playlist.json`).
Pasos manuales que debes recordarle al usuario: (1) en Studio, S1 → "Video relacionado" = el largo (solo cuando el largo sea público); (2) comentario fijado en cada Short con el link al largo, y en el largo con la playlist.

## Piloto automático (desde 2026-12-01)
El ciclo semanal completo (medir → aprender → investigar → guion → imágenes → render → subir) está en `canales/AUTOPILOTO.md`. Lo ejecuta una tarea programada de Claude los lunes, después de que Windows genere el informe (`reporte.py --no-interactivo`, 08:00).
- Decisiones: aplicar las reglas CONFIRMADAS de `canales/aprendizaje/reglas.md` (generadas por `aprendizaje.py` con las vistas a 7 días) y una sola prueba nueva por producción (`"prueba"` en guion.json).
- Modo en `canales/autopiloto.json` (`supervisado` = pide "apruebo" del guion).
- Si hay `canales/reportes/ALERTA.json` (token caducado), se avisa y se para.
