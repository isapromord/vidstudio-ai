# Reglas aprendidas — La Mente Observadora (español)
Actualizado 2026-12-14 con 42 piezas públicas. Métrica: vistas a 7 días como múltiplo de la mediana del mismo tipo (Analytics API). CONFIRMADA = ≥3 con y ≥3 sin, y cociente ≥1.5. Ojo: correlación, no causa (los rasgos se mezclan entre sí y con la fecha).

| Estado | Tipo | Rasgo | Con (n) | Sin (n) | Mediana con | Mediana sin | Cociente |
|---|---|---|---|---|---|---|---|
| CONFIRMADA | short | El título nombra a Maquiavelo | 10 | 17 | 1.77x | 0.94x | 1.88x |
| CONFIRMADA | short | El título nombra a un pensador (Maquiavelo, Séneca, Marco Aurelio…) | 13 | 14 | 1.68x | 0.92x | 1.84x |
| HIPÓTESIS | largo | Miniatura en duelo (dos rostros) | 1 | 3 | 4.04x | 1.0x | 4.04x |
| HIPÓTESIS | largo | El título nombra a un pensador (Maquiavelo, Séneca, Marco Aurelio…) | 2 | 3 | 2.98x | 0.79x | 3.78x |
| HIPÓTESIS | largo | El título nombra a Maquiavelo | 2 | 3 | 2.98x | 0.79x | 3.78x |
| HIPÓTESIS | largo | El título habla de 'tú/te/tu' | 2 | 3 | 2.52x | 0.79x | 3.19x |
| HIPÓTESIS | largo | Publicado en sábado o domingo | 2 | 3 | 2.52x | 0.79x | 3.19x |
| HIPÓTESIS | largo | El título menciona manipulación/manipulador | 2 | 3 | 2.42x | 1.0x | 2.42x |
| HIPÓTESIS | largo | Largo de menos de 12 min | 2 | 3 | 2.13x | 1.0x | 2.13x |
| HIPÓTESIS | short | El título menciona manipulación/manipulador | 7 | 20 | 1.32x | 0.97x | 1.36x |
| HIPÓTESIS | short | Publicado en sábado o domingo | 9 | 18 | 0.99x | 1.02x | 0.97x |
| HIPÓTESIS | short | El título habla de 'tú/te/tu' | 12 | 15 | 0.88x | 1.03x | 0.85x |
| HIPÓTESIS | short | El título empieza por 'Cómo…' | 1 | 26 | 0.83x | 1.02x | 0.82x |
| HIPÓTESIS | largo | El título empieza por 'Cómo…' | 1 | 4 | 1.0x | 1.36x | 0.74x |
| HIPÓTESIS | largo | El título lleva un número | 3 | 2 | 0.79x | 2.98x | 0.26x |
| HIPÓTESIS | largo | El título es una pregunta / 'Por qué…' | 1 | 4 | 0.22x | 1.46x | 0.15x |

## Cómo se usan
- 80 %: cada producción aplica las reglas CONFIRMADAS.
- 20 %: una sola variable nueva por producción, anotada en guion.json como `"prueba": {"variable": "…", "piezas": ["S3"]}`.
- Una regla RETIRADA deja de aplicarse. Las HIPÓTESIS con más cociente son las candidatas a probar.

## Pruebas registradas
| Pieza | Variable | Vistas 7 d | x mediana |
|---|---|---|---|
| NUNCA Digas Sí de Inmediato a Estas 7 Peticiones:  | El título del largo habla de 'tú/te/tu' | None | None |
| El Arte de Ser Indiferente a Todo y a Todos (Maqui | El título del largo nombra a un pensador (Maquiavelo y Séneca) | 187 | 1.93 |
