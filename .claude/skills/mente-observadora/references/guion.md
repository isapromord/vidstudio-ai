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

## Rotación entre videos (aprobada por el usuario el 2026-12-14)
YouTube desmonetiza por "contenido inauténtico": lo genérico o repetitivo (política de julio de 2026). Revisa el **canal entero**: misma forma de título, misma miniatura y misma primera frase en muchos videos. Por eso, antes de cerrar el guion, comparar con lo ya subido (`output/*/guion/guion.json` del mismo canal):
- **Apertura:** el tipo de apertura del largo no repite ninguno de los 3 largos anteriores, y la primera frase no empieza con las mismas 2 palabras que ninguna de las últimas 10 piezas (largo o Short). Prohibido por ahora "Hay un/una…" (ya se usó en 4 largos). Tipos que rotan:
  - **arranque en frío**: en plena escena ("La mano de Cesare Borgia todavía temblaba cuando…");
  - **pregunta** ("¿Por qué la persona que más te respeta nunca te lo dice?");
  - **creencia equivocada** ("Te enseñaron que el que grita gana. Es al revés.");
  - **cifra impactante** ("Tienes cuatro segundos antes de que alguien decida si puede manipularte.");
  - **un objeto** del que nace la historia ("Esta carta de 1513 explica por qué…").
  Anotar el tipo en `"apertura_tipo"` de la primera escena (además de `"gancho_tipo"`). En los 7 Shorts de una producción, ninguna primera frase empieza igual que otra.
- **Título:** no repetir el molde de título de los 2 largos anteriores. Banco de moldes probados (rotar; se pueden "torcer" cambiando una sola pieza: el tema, el molde o el público):
  - "Todas las ___ explicadas en ___ minutos" (The Analyst: "Every Manipulation Tactic in 16 Minutes", 3,7M);
  - "La psicología de las personas que ___" (126× la media de su canal);
  - "Algo raro está pasando con ___" (180×);
  - "Cómo ___ realmente ___" / "Lo que nadie te dice de ___";
  - "NUNCA/NO ___: ___" (orden o aviso);
  - "Número + leyes/tácticas + ___" (el más usado hasta ahora: espaciarlo);
  - "___ para escuchar antes de dormir" (recopilatorio; versión tranquila del mismo tema).
  Maquiavelo sigue en el título (regla CONFIRMADA), pero en posición y forma distintas, no siempre como coletilla "| Maquiavelo".
- **Miniatura:** el estilo de la miniatura A no repite el del largo anterior (rotar `grabado`, `calido`, `rojo`).
- **Aporte propio:** cada guion lleva `"aporte": "Otros videos sobre esto dicen X; este añade Y"`. Si no se puede escribir, el tema no se produce.
- **Torcer, no copiar:** una copia exacta de un outlier saca cerca del 2 % de sus vistas, porque el público ya lo vio. Mantener lo que atrae el clic (miedo, curiosidad) y cambiar el tema, el molde o el público.

## IDs
`L01…` para el largo y `S1_01…` para los Shorts, todos únicos. Ningún `visual` puede repetirse.
