# guion/guion.json

```json
{
  "tema": "…",
  "prueba": {"variable": "<una sola variable>", "piezas": ["<pieza>"]},
  "largo": {
    "titulo_opciones": ["5 opciones"], "titulo": "≤100 caracteres",
    "descripcion": "2 primeras líneas con la keyword principal…",
    "tags": ["15-20"], "hashtags": ["#3 oficiales"],
    "miniatura": {"texto": "2-5 PALABRAS", "palabra": "clave (caja amarilla)", "escena": "L03", "duelo": true},
    "escenas": [{"id": "L01", "fase": "hook|ley|cierre", "capitulo": "solo al iniciar capítulo",
                 "narracion": "texto narrado", "visual": "descripción visual única, en inglés",
                 "arte": "búsqueda en inglés de una obra real (opcional)"}]
  },
  "shorts": [{"id": "S1", "titulo": "…", "descripcion": "…", "tags": [], "hashtags": ["#shorts", "…"],
              "miniatura": {"texto": "…", "palabra": "…"},
              "escenas": [{"id": "S1_01", "fase": "hook|diagnostico|contraste|cta", "narracion": "…",
                           "visual": "…", "arte": "…"}]}]
}
```

## `arte` (nuevo, diciembre de 2026)
Es la consulta para Wikimedia Commons. Debe ser concreta: personaje u obra, más el tipo de imagen.

| Bien | Mal |
|---|---|
| `"Seneca bust"` | `"stoic man"` (no es una obra) |
| `"Machiavelli portrait Santi di Tito"` | `"golden thread darkness"` (concepto abstracto: dejar sin `arte` y que Z-Image genere el `visual`) |
| `"Death of Seneca painting"` | |
| `"Marcus Aurelius equestrian statue"` | |
| `"Caravaggio Judith"` | |

`visual` sigue siendo obligatorio: lo usan Z-Image y el plan de escenas.

## Largo
2.200-2.800 palabras, en 4 fases:
1. Hook de retención de 0:00 a 1:15, con un AVANCE que se paga en el cierre.
2. 8-10 leyes de unos 2 min cada una, con un microgancho al final de cada ley.
3. Cierre estoico.
4. Llamado a guardar y suscribirse.

Al menos 3 capítulos, y la primera escena lleva `capitulo`. Cada escena tiene entre 20 y 60 palabras (8-25 s).

## Shorts
7 Shorts de 100-130 palabras (con 105-114 salen 50-54 s). Cada uno sale de una ley distinta, con texto y escenas **nuevos**.
Estructura: hook de 3 s, diagnóstico, contraste ("el débil reacciona / la mente observadora…"), cierre pidiendo guardar.
Regla CONFIRMADA vigente: revisar `canales/aprendizaje/reglas.md` (p. ej. el nombre del pensador en el título).

## IDs
`L01…` para el largo y `S1_01…` para los Shorts, todos únicos. Ningún `visual` puede repetirse.
