"""
Pruebas del proyecto Sudoku (Generador y resolvedor).
Ejecutar en la misma carpeta que sudoku.py:   python pruebas_informe.py
Imprime: A) casos de prueba, B) tiempos de generacion por nivel,
C) comparacion Backtracking basico (alt. B) vs propagacion + MRV (alt. C).
"""
import random
import statistics as est
import time

from sudoku import (TAM, candidatos, conflictos_tablero, contar_soluciones,
                    copiar_tablero, generar_sudoku, propagar_restricciones,
                    buscar_mejor_vacia, resolver_backtracking, validar_tablero)

NIVELES = {"Facil": 35, "Medio": 43, "Dificil": 50, "Experto": 55}


def ms(inicio):
    return (time.perf_counter() - inicio) * 1000


def vacio():
    return [[0] * TAM for _ in range(TAM)]


# ------------------------------------------------------------------
# A) CASOS DE PRUEBA
# ------------------------------------------------------------------
def casos_de_prueba():
    random.seed(2026)
    resultados = []

    def registrar(nombre, entrada, esperada, obtenida, ok):
        resultados.append((nombre, entrada, esperada, obtenida, "OK" if ok else "FALLA"))

    # 1) Normal: tablero medio generado
    puzzle, solucion, _ = generar_sudoku(NIVELES["Medio"])
    llenas = sum(1 for f in puzzle for v in f if v)
    t = time.perf_counter()
    copia = copiar_tablero(puzzle)
    resuelto = resolver_backtracking(copia)
    tiempo = ms(t)
    valido, _ = validar_tablero(copia, completo=True)
    unica = contar_soluciones(puzzle, 2) == 1
    registrar("Normal", f"Tablero medio ({llenas} casillas llenas)",
              "Resuelto, valido y con solucion unica",
              f"Resuelto={resuelto}, valido={valido}, unica={unica}, igual a la solucion={copia == solucion}, {tiempo:.1f} ms",
              resuelto and valido and unica and copia == solucion)

    # 2) Limite: tablero vacio
    t = time.perf_counter()
    copia = vacio()
    resuelto = resolver_backtracking(copia)
    tiempo = ms(t)
    valido, _ = validar_tablero(copia, completo=True)
    n = contar_soluciones(vacio(), 2)
    registrar("Limite", "Tablero vacio (0 casillas llenas)",
              "Genera una solucion valida; el conteo detecta multiples soluciones (2)",
              f"Resuelto={resuelto}, valido={valido}, contar_soluciones={n}, {tiempo:.1f} ms",
              resuelto and valido and n == 2)

    # 3) Limite: tablero completo
    completo = copiar_tablero(solucion)
    copia = copiar_tablero(completo)
    resuelto = resolver_backtracking(copia)
    n = contar_soluciones(completo, 2)
    registrar("Limite", "Tablero completo (81 casillas llenas)",
              "Lo reconoce como resuelto, sin cambios, 1 solucion",
              f"Resuelto={resuelto}, sin cambios={copia == completo}, contar_soluciones={n}",
              resuelto and copia == completo and n == 1)

    # 4) Especial (debe fallar): sin repeticiones pero sin solucion
    malo = vacio()
    for c in range(8):
        malo[0][c] = c + 1          # fila 1: 1..8
    malo[1][8] = 9                  # un 9 en la columna 9
    valido, _ = validar_tablero(malo)
    resuelve = resolver_backtracking(copiar_tablero(malo))
    registrar("Especial (debe fallar)", "Fila 1 con 1 al 8 y un 9 en la columna 9 (fila 2)",
              "Cumple las reglas pero informa que no hay solucion",
              f"validar_tablero={valido}, resolver_backtracking={resuelve}",
              valido and not resuelve)

    # 5) Adicional: numero repetido en una fila
    rep = vacio()
    rep[0][0] = 5
    rep[0][4] = 5
    conf = conflictos_tablero(rep)
    valido, _ = validar_tablero(rep)
    resuelve = resolver_backtracking(copiar_tablero(rep))
    registrar("Adicional", "Dos 5 en la fila 1 (columnas 1 y 5)",
              "Detecta 2 casillas en conflicto y no resuelve",
              f"Conflictos={len(conf)}, validar={valido}, resolver={resuelve}",
              len(conf) == 2 and not valido and not resuelve)

    # 6) Adicional: valor fuera de rango y tamano incorrecto
    fuera = vacio()
    fuera[4][4] = 10
    v1, _ = validar_tablero(fuera)
    v2, _ = validar_tablero([[0] * 9 for _ in range(8)])
    registrar("Adicional", "Un 10 en el centro; tablero de 8 filas",
              "Rechaza ambos tableros", f"Valido(10)={v1}, valido(8 filas)={v2}",
              (not v1) and (not v2))

    # 7) Adicional: tablero con varias soluciones (pocas pistas)
    pocas = vacio()
    for c in range(9):
        pocas[0][c] = c + 1
    n = contar_soluciones(pocas, 2)
    registrar("Adicional", "Solo la fila 1 llena (9 casillas llenas)",
              "Detecta que no es unico (conteo = 2)", f"contar_soluciones={n}", n == 2)
    return resultados


# ------------------------------------------------------------------
# B) TIEMPOS DE GENERACION
# ------------------------------------------------------------------
def tiempos_generacion(corridas=10):
    random.seed(7)
    filas = []
    for nombre, vacias in NIVELES.items():
        tiempos, quitadas, unicas = [], [], 0
        for _ in range(corridas):
            t = time.perf_counter()
            puzzle, _, e = generar_sudoku(vacias)
            tiempos.append(ms(t))
            quitadas.append(e)
            unicas += contar_soluciones(puzzle, 2) == 1
        filas.append((nombre, vacias, est.mean(tiempos), min(tiempos), max(tiempos),
                      min(quitadas), unicas, corridas))
    return filas


# ------------------------------------------------------------------
# C) COMPARACION: backtracking basico vs propagacion + MRV
# ------------------------------------------------------------------
def resolver_basico(tablero, tope=3_000_000):
    """Alternativa B: primera casilla vacia (por filas), sin propagacion ni MRV."""
    nodos = [0]

    def rec():
        for f in range(TAM):
            for c in range(TAM):
                if tablero[f][c] == 0:
                    for n in candidatos(tablero, f, c):
                        nodos[0] += 1
                        if nodos[0] > tope:
                            return None
                        tablero[f][c] = n
                        r = rec()
                        if r is None:
                            return None
                        if r:
                            return True
                        tablero[f][c] = 0
                    return False
        return True

    r = rec()
    return r, nodos[0]


def resolver_mrv(tablero):
    """Alternativa C: misma logica que resolver_backtracking, pero contando nodos."""
    nodos = [0]

    def rec(actual):
        nodos[0] += 1
        if not propagar_restricciones(actual):
            return False
        sel = buscar_mejor_vacia(actual)
        if sel is None:
            return True
        f, c, ops = sel
        for n in ops:
            rama = copiar_tablero(actual)
            rama[f][c] = n
            if rec(rama):
                return True
        return False

    return rec(copiar_tablero(tablero)), nodos[0]


def comparacion(cantidad=10):
    random.seed(11)
    filas = []
    for nombre, vacias in NIVELES.items():
        nb, tb, nc, tc, cortados = [], [], [], [], 0
        for _ in range(cantidad):
            puzzle, _, _ = generar_sudoku(vacias)
            t = time.perf_counter()
            r, n = resolver_basico(copiar_tablero(puzzle))
            tb.append(ms(t))
            if r is None:
                cortados += 1
            nb.append(n)
            t = time.perf_counter()
            _, n = resolver_mrv(puzzle)
            tc.append(ms(t))
            nc.append(n)
        filas.append((nombre, est.mean(nb), max(nb), est.mean(tb),
                      est.mean(nc), max(nc), est.mean(tc), cortados, cantidad))
    return filas


if __name__ == "__main__":
    print("A) CASOS DE PRUEBA")
    for r in casos_de_prueba():
        print(f"  [{r[4]}] {r[0]} | {r[1]}\n        esperada: {r[2]}\n        obtenida: {r[3]}")

    print("\nB) GENERACION (10 corridas por nivel)")
    print("  nivel     vacias  prom(ms)  min   max   min.quitadas  unicas")
    for n, v, m, a, b, q, u, k in tiempos_generacion():
        print(f"  {n:<9} {v:<7} {m:<9.0f} {a:<5.0f} {b:<5.0f} {q:<13} {u}/{k}")

    print("\nC) BACKTRACKING BASICO (B) vs PROPAGACION + MRV (C), 10 tableros por nivel")
    print("  nivel     nodos B (prom/max)   ms B     nodos C (prom/max)  ms C    B cortado")
    for n, pb, mb, tb, pc, mc, tc, cor, tot in comparacion():
        print(f"  {n:<9} {pb:>9.0f}/{mb:<9}  {tb:>7.0f}  {pc:>8.1f}/{mc:<7}  {tc:>6.0f}  {cor}/{tot}")
