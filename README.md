# Generador y resolvedor de Sudoku

Proyecto Final del curso Análisis de Algoritmos y Estrategias de Programación (COMP1303A, UPN).
Caso 02: generador y resolvedor de Sudokus.

Aplicación de escritorio en Python (Tkinter) que genera tableros de Sudoku de cuatro niveles
de dificultad con solución única y los resuelve con Backtracking, propagación de restricciones
(Naked Singles y Hidden Singles) y la heurística MRV.

## Integrantes
- Navarro Olortegui Helderyeins Jelever
- Torres Fuchs Carlos Fabricio
- Silva Hoyos Cristian Fernando
- Trejo Torres Jeremy Jonathan

## Requisitos
- Python 3 (probado con Python 3.13) con Tkinter disponible.
- No requiere paquetes externos.

## Archivos
- `sudoku.py`: algoritmos (candidatos, validación, propagación, MRV, backtracking, conteo de
  soluciones, generador) y la interfaz gráfica `SudokuApp`.
- `pruebas_informe.py`: casos de prueba y mediciones del informe.

## Ejecución
```
python sudoku.py
python pruebas_informe.py
```
En Windows también puede usarse `py sudoku.py`.

## Niveles
| Nivel | Casillas vacías | Pistas iniciales |
|---|---|---|
| Fácil | 35 | 46 |
| Medio | 43 | 38 |
| Difícil | 50 | 31 |
| Experto | 55 | 26 |

El generador quita una casilla a la vez y cuenta las soluciones hasta un máximo de dos: si el
tablero deja de tener solución única, la casilla se restaura.
