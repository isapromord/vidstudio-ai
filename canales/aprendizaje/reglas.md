# Reglas aprendidas — La Mente Observadora (español)
Actualizado 2026-12-02 con 26 piezas públicas. Métrica: vistas a 7 días como múltiplo de la mediana del mismo tipo (Analytics API). CONFIRMADA = ≥3 con y ≥3 sin, y cociente ≥1.5. Ojo: correlación, no causa (los rasgos se mezclan entre sí y con la fecha).

| Estado | Tipo | Rasgo | Con (n) | Sin (n) | Mediana con | Mediana sin | Cociente |
|---|---|---|---|---|---|---|---|
| CONFIRMADA | short | El título nombra a un pensador (Maquiavelo, Séneca, Marco Aurelio…) | 7 | 13 | 1.87x | 0.77x | 2.43x |
| CONFIRMADA | short | El título nombra a Maquiavelo | 7 | 13 | 1.87x | 0.77x | 2.43x |
| CONFIRMADA | short | El título menciona manipulación/manipulador | 4 | 16 | 1.59x | 0.82x | 1.94x |
| HIPÓTESIS | largo | El título nombra a un pensador (Maquiavelo, Séneca, Marco Aurelio…) | 1 | 3 | 4.51x | 0.89x | 5.07x |
| HIPÓTESIS | largo | El título nombra a Maquiavelo | 1 | 3 | 4.51x | 0.89x | 5.07x |
| HIPÓTESIS | largo | El título habla de 'tú/te/tu' | 2 | 2 | 2.81x | 0.56x | 4.97x |
| HIPÓTESIS | largo | Publicado en sábado o domingo | 2 | 2 | 2.81x | 0.56x | 4.97x |
| HIPÓTESIS | largo | Miniatura en duelo (dos rostros) | 1 | 2 | 4.51x | 1.0x | 4.51x |
| HIPÓTESIS | largo | El título menciona manipulación/manipulador | 2 | 2 | 2.7x | 0.68x | 4.0x |
| HIPÓTESIS | largo | Largo de menos de 12 min | 2 | 2 | 2.38x | 1.0x | 2.38x |
| HIPÓTESIS | largo | El título empieza por 'Cómo…' | 1 | 3 | 1.11x | 0.89x | 1.25x |
| HIPÓTESIS | short | El título empieza por 'Cómo…' | 1 | 19 | 0.7x | 1.11x | 0.63x |
| HIPÓTESIS | short | Publicado en sábado o domingo | 7 | 13 | 0.77x | 1.26x | 0.61x |
| HIPÓTESIS | short | El título habla de 'tú/te/tu' | 10 | 10 | 0.58x | 1.34x | 0.44x |
| HIPÓTESIS | largo | El título es una pregunta / 'Por qué…' | 1 | 3 | 0.24x | 1.11x | 0.22x |
| HIPÓTESIS | largo | El título lleva un número | 3 | 1 | 0.89x | 4.51x | 0.2x |

## Cómo se usan
- 80 %: cada producción aplica las reglas CONFIRMADAS.
- 20 %: una sola variable nueva por producción, anotada en guion.json como `"prueba": {"variable": "…", "piezas": ["S3"]}`.
- Una regla RETIRADA deja de aplicarse. Las HIPÓTESIS con más cociente son las candidatas a probar.
