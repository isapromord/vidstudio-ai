# Datos y aprendizaje

- **`reporte.py`:** YouTube Analytics más el CTR, que se saca vía Reach (Reporting API). Escribe `canales/reportes/<fecha>_la_mente_observadora.md`. Windows lo ejecuta los lunes a las 08:00.
- **`aprendizaje.py actualizar`:** registra cada producción con sus vistas a 7 días y actualiza `canales/aprendizaje/reglas.md`.
  - Una regla CONFIRMADA se aplica siempre.
  - Una HIPÓTESIS se puede probar.
- **Regla 80/20:** cada producción hace **una sola prueba**: `"prueba": {"variable": ..., "piezas": [...]}`. Se elige la HIPÓTESIS con mayor cociente que se pueda probar.
- **Cadena de fuentes** (`canales/PLAYBOOK.md` §2b): NexLev → vidIQ → Trends/Studio/API → RSS/web.
  - Si una fuente da rate limit, 0 créditos o una respuesta vacía, se pasa sola a la siguiente.
  - Hay que anotar la fuente de cada evidencia.

## `output/_temas/<fecha>/temas.json`
```json
{"resumen": "patrones observados",
 "temas": [{"tema": "…", "angulo": "…", "titulo_gancho": "…", "miniatura_texto": "…",
            "por_que": "…", "shorts": ["7 ganchos"],
            "evidencia": [{"titulo": "…", "canal": "…", "vistas": 0, "multiplicador": 0, "url": "…"}],
            "keywords": [{"kw": "…", "volumen": 0, "competencia": 0}], "riesgos": "…",
            "puntuacion": {"curiosidad": 1-5, "demanda": 1-5, "emocion": 1-5,
                           "brecha": 1-5, "shorts": 1-5, "marca": 1-5}}]}
```
Pesos sobre 100:

| Criterio | Peso |
|---|---|
| Curiosidad | 25 |
| Demanda | 25 |
| Emoción | 15 |
| Brecha | 15 |
| Shorts | 10 |
| Marca | 10 |

La evidencia tiene que ser real; nunca se inventa.

**Outliers:** buscar canales pequeños con un video muy por encima de su mediana, porque ese tema ya está probado. Después hay que "doblar el nicho", es decir, llevar ese tema al ángulo estoico o psicológico del canal.
