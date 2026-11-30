# Generador y resolvedor de Sudoku (Backtracking + Propagación + MRV)

Proyecto final del curso **COMP1303A** (*Análisis de Algoritmos y Estrategias de Programación*).

## Funcionalidades
- Generación de tableros de 9 × 9 con cuatro niveles (`Facil`, `Medio`, `Dificil`, `Experto`) verificando solución única.
- Resolución mediante propagación de restricciones (*naked singles* y *hidden singles*), heurística MRV y *backtracking*.
- Interfaz gráfica en `tkinter` con validación de reglas, pistas, comprobación y reinicio.

## Ejecución
Requiere Python 3 con `tkinter` disponible:
```bash
python sudoku.py
