# guion/guion.json

```json
{
  "tema": "…",
  "prueba": {"variable": "<una sola variable>", "piezas": ["<pieza>"]},
  "largo": {
    "estilo_visual": "pintura|grabado|rojo|oscuro (el mismo estilo que la miniatura A; vale aquí o en la raíz)",
    "titulo_opciones": ["5 opciones"], "titulo": "≤100 caracteres",
    "descripcion": "2 primeras líneas con la keyword principal…",
    "tags": ["15-20"], "hashtags": ["#3 oficiales"],
    "miniatura": {"texto": "2-5 PALABRAS", "palabra": "clave (caja amarilla)", "escena": "L03", "duelo": true},
    "escenas": [{"id": "L01", "fase": "hook|ley|cierre", "capitulo": "solo al iniciar capítulo",
                 "narracion": "texto narrado", "visual": "descripción visual única, en inglés",
                 "visuales": ["un prompt en inglés por cada ~6 s de narración (opcional; si falta se deriva de visual)"],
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
Bucle: la última frase deja la idea abierta y conecta con la primera (p. ej. cierra "…por eso, la próxima vez que te pidan algo," y el Short abre "nunca digas que sí de inmediato"). Si el bucle rompe el llamado al largo, el llamado va en el comentario fijado y en el enlace, no en la voz.

## Ganchos: 5 tipos (idea tomada de la skill abierta claude-youtube, MIT)
| Tipo (`gancho_tipo`) | Ejemplo | Riesgo de abandono |
|---|---|---|
| `amenaza` | "Si alguien te hace esta pregunta, te está manipulando." | bajo si es concreta |
| `curiosidad` | "Maquiavelo escondió esta regla en una carta que casi le cuesta la vida." | bajo, si se paga pronto |
| `problema` | "Dices que sí a todo y luego te odias por ello. Esto lo explica." | medio |
| `historia` | "En 1513, un hombre torturado escribió el libro más peligroso de la historia." | medio-alto: necesita tensión en la 2ª frase |
| `prueba_social` | "Los que más poder tienen hacen esto antes de responder." | medio |
Reglas: la primera frase sola tiene que entenderse sin contexto; nada de saludos, "hoy vamos a ver" ni el nombre del canal; la promesa se paga antes de 20 s en el Short y el avance del largo se paga en el cierre.

## IDs
`L01…` para el largo y `S1_01…` para los Shorts, todos únicos. Ningún `visual` puede repetirse.
