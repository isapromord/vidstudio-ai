# Reglas aprendidas — La Mente Observadora (español)
Actualizado 2026-12-07 con 31 piezas públicas. Métrica: vistas a 7 días como múltiplo de la mediana del mismo tipo (Analytics API). CONFIRMADA = ≥3 con y ≥3 sin, y cociente ≥1.5. Ojo: correlación, no causa (los rasgos se mezclan entre sí y con la fecha).

| Estado | Tipo | Rasgo | Con (n) | Sin (n) | Mediana con | Mediana sin | Cociente |
|---|---|---|---|---|---|---|---|
| CONFIRMADA | short | El título nombra a un pensador (Maquiavelo, Séneca, Marco Aurelio…) | 8 | 14 | 1.96x | 0.88x | 2.23x |
| CONFIRMADA | short | El título nombra a Maquiavelo | 8 | 14 | 1.96x | 0.88x | 2.23x |
| CONFIRMADA | short | El título menciona manipulación/manipulador | 6 | 16 | 1.45x | 0.93x | 1.56x |
| HIPÓTESIS | largo | El título nombra a un pensador (Maquiavelo, Séneca, Marco Aurelio…) | 1 | 3 | 4.51x | 0.89x | 5.07x |
| HIPÓTESIS | largo | El título nombra a Maquiavelo | 1 | 3 | 4.51x | 0.89x | 5.07x |
| HIPÓTESIS | largo | El título habla de 'tú/te/tu' | 2 | 2 | 2.81x | 0.56x | 4.97x |
| HIPÓTESIS | largo | Publicado en sábado o domingo | 2 | 2 | 2.81x | 0.56x | 4.97x |
| HIPÓTESIS | largo | Miniatura en duelo (dos rostros) | 1 | 2 | 4.51x | 1.0x | 4.51x |
| HIPÓTESIS | largo | El título menciona manipulación/manipulador | 2 | 2 | 2.7x | 0.68x | 4.0x |
| HIPÓTESIS | largo | Largo de menos de 12 min | 2 | 2 | 2.38x | 1.0x | 2.38x |
| HIPÓTESIS | largo | El título empieza por 'Cómo…' | 1 | 3 | 1.11x | 0.89x | 1.25x |
| HIPÓTESIS | short | El título empieza por 'Cómo…' | 1 | 21 | 0.8x | 1.01x | 0.79x |
| HIPÓTESIS | short | Publicado en sábado o domingo | 7 | 15 | 0.87x | 1.27x | 0.69x |
| HIPÓTESIS | short | El título habla de 'tú/te/tu' | 11 | 11 | 0.8x | 1.27x | 0.63x |
| HIPÓTESIS | largo | El título es una pregunta / 'Por qué…' | 1 | 3 | 0.24x | 1.11x | 0.22x |
| HIPÓTESIS | largo | El título lleva un número | 3 | 1 | 0.89x | 4.51x | 0.2x |

## Cómo se usan
- 80 %: cada producción aplica las reglas CONFIRMADAS.
- 20 %: una sola variable nueva por producción, anotada en guion.json como `"prueba": {"variable": "…", "piezas": ["S3"]}`.
- Una regla RETIRADA deja de aplicarse. Las HIPÓTESIS con más cociente son las candidatas a probar.

## Pruebas registradas
| Pieza | Variable | Vistas 7 d | x mediana |
|---|---|---|---|
| El Arte de Ser Indiferente a Todo y a Todos (Maqui | El título del largo nombra a un pensador (Maquiavelo y Séneca) | None | None |
