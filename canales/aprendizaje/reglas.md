# Reglas aprendidas — La Mente Observadora (español)
Actualizado 2026-12-10 con 34 piezas públicas. Métrica: vistas a 7 días como múltiplo de la mediana del mismo tipo (Analytics API). CONFIRMADA = ≥3 con y ≥3 sin, y cociente ≥1.5. Ojo: correlación, no causa (los rasgos se mezclan entre sí y con la fecha).

| Estado | Tipo | Rasgo | Con (n) | Sin (n) | Mediana con | Mediana sin | Cociente |
|---|---|---|---|---|---|---|---|
| CONFIRMADA | short | El título nombra a un pensador (Maquiavelo, Séneca, Marco Aurelio…) | 9 | 14 | 1.81x | 0.89x | 2.03x |
| CONFIRMADA | short | El título nombra a Maquiavelo | 9 | 14 | 1.81x | 0.89x | 2.03x |
| CONFIRMADA | short | El título menciona manipulación/manipulador | 6 | 17 | 1.46x | 0.88x | 1.66x |
| HIPÓTESIS | largo | Miniatura en duelo (dos rostros) | 1 | 3 | 4.04x | 1.0x | 4.04x |
| HIPÓTESIS | largo | El título nombra a un pensador (Maquiavelo, Séneca, Marco Aurelio…) | 2 | 3 | 2.97x | 0.79x | 3.76x |
| HIPÓTESIS | largo | El título nombra a Maquiavelo | 2 | 3 | 2.97x | 0.79x | 3.76x |
| HIPÓTESIS | largo | El título habla de 'tú/te/tu' | 2 | 3 | 2.52x | 0.79x | 3.19x |
| HIPÓTESIS | largo | Publicado en sábado o domingo | 2 | 3 | 2.52x | 0.79x | 3.19x |
| HIPÓTESIS | largo | El título menciona manipulación/manipulador | 2 | 3 | 2.42x | 1.0x | 2.42x |
| HIPÓTESIS | largo | Largo de menos de 12 min | 2 | 3 | 2.13x | 1.0x | 2.13x |
| HIPÓTESIS | short | El título empieza por 'Cómo…' | 1 | 22 | 0.81x | 1.01x | 0.8x |
| HIPÓTESIS | short | Publicado en sábado o domingo | 7 | 16 | 0.88x | 1.15x | 0.77x |
| HIPÓTESIS | largo | El título empieza por 'Cómo…' | 1 | 4 | 1.0x | 1.34x | 0.74x |
| HIPÓTESIS | short | El título habla de 'tú/te/tu' | 11 | 12 | 0.81x | 1.15x | 0.7x |
| HIPÓTESIS | largo | El título lleva un número | 3 | 2 | 0.79x | 2.97x | 0.27x |
| HIPÓTESIS | largo | El título es una pregunta / 'Por qué…' | 1 | 4 | 0.22x | 1.45x | 0.15x |

## Cómo se usan
- 80 %: cada producción aplica las reglas CONFIRMADAS.
- 20 %: una sola variable nueva por producción, anotada en guion.json como `"prueba": {"variable": "…", "piezas": ["S3"]}`.
- Una regla RETIRADA deja de aplicarse. Las HIPÓTESIS con más cociente son las candidatas a probar.

## Pruebas registradas
| Pieza | Variable | Vistas 7 d | x mediana |
|---|---|---|---|
| El Arte de Ser Indiferente a Todo y a Todos (Maqui | El título del largo nombra a un pensador (Maquiavelo y Séneca) | 184 | 1.9 |
