import random
import tkinter as tk
from tkinter import ttk, messagebox

TAM = 9
DIGITOS = set(range(1, 10))


# ============================================================
# FUNCIONES BASICAS DEL TABLERO
# ============================================================

def copiar_tablero(tablero):
    return [fila[:] for fila in tablero]


def candidatos(tablero, fila, columna):
    """Devuelve los numeros que respetan fila, columna y bloque 3x3."""
    usados = set(tablero[fila])
    usados.update(tablero[f][columna] for f in range(TAM))

    inicio_fila = (fila // 3) * 3
    inicio_columna = (columna // 3) * 3

    for f in range(inicio_fila, inicio_fila + 3):
        for c in range(inicio_columna, inicio_columna + 3):
            usados.add(tablero[f][c])

    return sorted(DIGITOS - usados)


def unidades_sudoku():
    """Construye las 27 unidades: 9 filas, 9 columnas y 9 bloques."""
    unidades = []

    for f in range(TAM):
        unidades.append([(f, c) for c in range(TAM)])

    for c in range(TAM):
        unidades.append([(f, c) for f in range(TAM)])

    for inicio_f in range(0, TAM, 3):
        for inicio_c in range(0, TAM, 3):
            bloque = []
            for f in range(inicio_f, inicio_f + 3):
                for c in range(inicio_c, inicio_c + 3):
                    bloque.append((f, c))
            unidades.append(bloque)

    return unidades


UNIDADES = unidades_sudoku()


def conflictos_tablero(tablero):
    """Devuelve las posiciones que repiten un valor en fila, columna o bloque."""
    conflictos = set()

    for unidad in UNIDADES:
        posiciones_por_numero = {}
        for f, c in unidad:
            valor = tablero[f][c]
            if valor != 0:
                posiciones_por_numero.setdefault(valor, []).append((f, c))

        for posiciones in posiciones_por_numero.values():
            if len(posiciones) > 1:
                conflictos.update(posiciones)

    return conflictos


def validar_tablero(tablero, completo=False):
    """Valida reglas; si completo=True también exige las 81 casillas llenas."""
    if len(tablero) != TAM or any(len(fila) != TAM for fila in tablero):
        return False, "El tablero debe tener 9 filas y 9 columnas."

    for fila in tablero:
        for valor in fila:
            if not isinstance(valor, int) or valor < 0 or valor > 9:
                return False, "Solo se permiten valores del 1 al 9 y ceros para vacíos."

    conflictos = conflictos_tablero(tablero)
    if conflictos:
        return False, "Hay numeros repetidos en una fila, columna o bloque 3 x 3."

    if completo and any(0 in fila for fila in tablero):
        return False, "El tablero todavia tiene casillas vacias."

    return True, "El tablero respeta las reglas del Sudoku."


# ============================================================
# PROPAGACION DE RESTRICCIONES
# ============================================================

def propagar_restricciones(tablero):
    """Aplica casillas forzadas (singles) y numeros unicos por unidad.

    Devuelve False si detecta una contradiccion. Las asignaciones se hacen
    sobre el tablero recibido; el solver trabaja con copias para poder
    retroceder sin perder el estado anterior.
    """
    while True:
        if conflictos_tablero(tablero):
            return False

        asignado = False

        # 1) Casillas con un solo candidato (naked singles).
        for f in range(TAM):
            for c in range(TAM):
                if tablero[f][c] == 0:
                    opciones = candidatos(tablero, f, c)
                    if len(opciones) == 0:
                        return False
                    if len(opciones) == 1:
                        tablero[f][c] = opciones[0]
                        asignado = True
                        break
            if asignado:
                break

        if asignado:
            continue

        # 2) En una fila/columna/bloque, un numero faltante con una sola
        #    posicion posible tambien queda determinado (hidden single).
        for unidad in UNIDADES:
            presentes = {tablero[f][c] for f, c in unidad if tablero[f][c] != 0}
            faltantes = DIGITOS - presentes

            for numero in faltantes:
                lugares = []
                for f, c in unidad:
                    if tablero[f][c] == 0 and numero in candidatos(tablero, f, c):
                        lugares.append((f, c))

                if len(lugares) == 0:
                    return False

                if len(lugares) == 1:
                    f, c = lugares[0]
                    tablero[f][c] = numero
                    asignado = True
                    break

            if asignado:
                break

        if not asignado:
            return True


# ============================================================
# HEURISTICA MRV Y BACKTRACKING
# ============================================================

def buscar_mejor_vacia(tablero):
    """MRV: elige la casilla vacia con menos candidatos disponibles."""
    mejor = None
    mejores_opciones = None

    for f in range(TAM):
        for c in range(TAM):
            if tablero[f][c] == 0:
                opciones = candidatos(tablero, f, c)

                if len(opciones) == 0:
                    return f, c, []

                if mejores_opciones is None or len(opciones) < len(mejores_opciones):
                    mejor = (f, c)
                    mejores_opciones = opciones

                    if len(opciones) == 1:
                        return f, c, opciones

    if mejor is None:
        return None

    return mejor[0], mejor[1], mejores_opciones


def resolver_backtracking(tablero, aleatorio=False):
    """Resuelve modificando tablero. Combina propagacion, MRV y backtracking."""
    def resolver_rec(actual):
        # Primero se propagan las restricciones conocidas.
        if not propagar_restricciones(actual):
            return False

        # Luego MRV escoge la casilla mas restringida.
        seleccion = buscar_mejor_vacia(actual)
        if seleccion is None:
            valido, _ = validar_tablero(actual, completo=True)
            return valido

        f, c, opciones = seleccion
        if not opciones:
            return False

        if aleatorio:
            random.shuffle(opciones)

        # Backtracking: probar, avanzar y retroceder si hay contradiccion.
        for numero in opciones:
            rama = copiar_tablero(actual)
            rama[f][c] = numero

            if resolver_rec(rama):
                actual[:] = copiar_tablero(rama)
                return True

        return False

    copia = copiar_tablero(tablero)
    if resolver_rec(copia):
        tablero[:] = copiar_tablero(copia)
        return True

    return False


def contar_soluciones(tablero, limite=2):
    """Cuenta soluciones hasta 'limite'; con 2 distingue unica de multiple."""
    def contar(actual, maximo):
        if maximo <= 0:
            return 0

        if not propagar_restricciones(actual):
            return 0

        seleccion = buscar_mejor_vacia(actual)
        if seleccion is None:
            valido, _ = validar_tablero(actual, completo=True)
            return 1 if valido else 0

        f, c, opciones = seleccion
        if not opciones:
            return 0

        total = 0
        for numero in opciones:
            rama = copiar_tablero(actual)
            rama[f][c] = numero
            total += contar(rama, maximo - total)

            if total >= maximo:
                return total

        return total

    return contar(copiar_tablero(tablero), limite)


# ============================================================
# GENERADOR DE SUDOKU
# ============================================================

def generar_sudoku(casillas_vacias):
    """Genera un tablero completo y quita pistas sin perder solucion unica."""
    solucion = [[0] * TAM for _ in range(TAM)]

    if not resolver_backtracking(solucion, aleatorio=True):
        raise RuntimeError("No se pudo generar el tablero completo.")

    puzzle = copiar_tablero(solucion)
    posiciones = [(f, c) for f in range(TAM) for c in range(TAM)]
    random.shuffle(posiciones)

    eliminadas = 0
    for f, c in posiciones:
        if eliminadas >= casillas_vacias:
            break

        original = puzzle[f][c]
        puzzle[f][c] = 0

        if contar_soluciones(puzzle, limite=2) == 1:
            eliminadas += 1
        else:
            puzzle[f][c] = original

    return puzzle, solucion, eliminadas


# ============================================================
# INTERFAZ GRAFICA
# ============================================================

class SudokuApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Sudoku - Generador y Resolutor")
        self.root.geometry("920x760")
        self.root.minsize(850, 700)
        self.root.configure(bg="#f3f5f8")

        self.dificultades = {
            "Facil": 35,
            "Medio": 43,
            "Dificil": 50,
            "Experto": 55
        }

        self.vars = [[tk.StringVar() for _ in range(TAM)] for _ in range(TAM)]
        self.celdas = [[None for _ in range(TAM)] for _ in range(TAM)]
        self.es_fija = [[False] * TAM for _ in range(TAM)]
        self.tablero_original = None
        self.solucion = None
        self.dificultad_actual = "Sin tablero"
        self.pistas_usadas = 0

        self._crear_interfaz()
        self._actualizar_estado("Preparando un Sudoku de dificultad media...")
        self._actualizar_progreso()
        # Al abrir la aplicacion, se genera automaticamente un tablero medio.
        self.root.after_idle(self.nuevo_sudoku)

    def _crear_interfaz(self):
        encabezado = tk.Frame(self.root, bg="#24364b", height=78)
        encabezado.pack(fill="x")
        encabezado.pack_propagate(False)

        tk.Label(encabezado, text="SUDOKU", bg="#24364b", fg="white",
                 font=("Segoe UI", 22, "bold")).pack(anchor="w", padx=22, pady=(10, 0))
        tk.Label(encabezado, text="Genera y resuelve tableros de Sudoku",
                 bg="#24364b", fg="#d9e4ef", font=("Segoe UI", 10)).pack(anchor="w", padx=24)

        cuerpo = tk.Frame(self.root, bg="#f3f5f8")
        cuerpo.pack(fill="both", expand=True, padx=16, pady=14)

        panel_izq = tk.Frame(cuerpo, bg="#f3f5f8", width=205)
        panel_izq.pack(side="left", fill="y", padx=(0, 15))
        panel_izq.pack_propagate(False)

        panel_der = tk.Frame(cuerpo, bg="white", highlightbackground="#d7dee8", highlightthickness=1)
        panel_der.pack(side="left", fill="both", expand=True)

        tk.Label(panel_izq, text="Nueva partida", bg="#f3f5f8", fg="#263548",
                 font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 6))

        fila = tk.Frame(panel_izq, bg="#f3f5f8")
        fila.pack(fill="x", pady=(0, 8))
        self.var_dificultad = tk.StringVar(value="Medio")
        self.selector_dificultad = ttk.Combobox(
            fila,
            textvariable=self.var_dificultad,
            values=list(self.dificultades),
            state="readonly",
            width=10
        )
        self.selector_dificultad.pack(side="left")
        # Al elegir otra dificultad, se genera inmediatamente un tablero nuevo.
        self.selector_dificultad.bind("<<ComboboxSelected>>", self._al_cambiar_dificultad)
        self._boton(fila, "Generar", self.nuevo_sudoku, "#2563eb").pack(side="left", padx=(5, 0))

        tk.Label(panel_izq, text="Acciones", bg="#f3f5f8", fg="#263548",
                 font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(7, 5))

        self._boton(panel_izq, "Comprobar tablero", self.comprobar_tablero).pack(fill="x", pady=3)
        self._boton(panel_izq, "Pedir una pista", self.dar_pista).pack(fill="x", pady=3)
        self._boton(panel_izq, "Resolver completo", self.resolver_tablero, "#0f766e").pack(fill="x", pady=3)
        self._boton(panel_izq, "Reiniciar partida", self.reiniciar_tablero).pack(fill="x", pady=3)

        tk.Frame(panel_izq, bg="#d7dee8", height=1).pack(fill="x", pady=11)
        tk.Label(panel_izq, text="Progreso", bg="#f3f5f8", fg="#263548",
                 font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.lbl_progreso = tk.Label(panel_izq, text="0 / 81 casillas", bg="#f3f5f8",
                                     fg="#475569", font=("Segoe UI", 9))
        self.lbl_progreso.pack(anchor="w", pady=(5, 1))
        self.lbl_pistas = tk.Label(panel_izq, text="Pistas utilizadas: 0", bg="#f3f5f8",
                                   fg="#475569", font=("Segoe UI", 9))
        self.lbl_pistas.pack(anchor="w")
        self.lbl_nivel = tk.Label(panel_izq, text="Tablero: Sin tablero", bg="#f3f5f8",
                                  fg="#475569", font=("Segoe UI", 9))
        self.lbl_nivel.pack(anchor="w", pady=(1, 0))

        tk.Frame(panel_izq, bg="#d7dee8", height=1).pack(fill="x", pady=11)
        tk.Label(panel_izq, text="Reglas", bg="#f3f5f8", fg="#263548",
                 font=("Segoe UI", 12, "bold")).pack(anchor="w")
        reglas = ("Cada fila debe tener del 1 al 9.\n"
                  "Cada columna debe tener del 1 al 9.\n"
                  "Cada bloque 3 x 3 debe tener\n"
                  "del 1 al 9 sin repetir.")
        tk.Label(panel_izq, text=reglas, justify="left", bg="#f3f5f8",
                 fg="#526174", font=("Segoe UI", 8)).pack(anchor="w", pady=(5, 0))

        panel_tablero = tk.Frame(panel_der, bg="white")
        panel_tablero.pack(fill="both", expand=True, padx=14, pady=(14, 7))

        tk.Label(panel_tablero, text="Tablero de juego", bg="white", fg="#263548",
                 font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 9))

        marco = tk.Frame(panel_tablero, bg="#263548", padx=3, pady=3)
        marco.pack(anchor="center")

        validar = (self.root.register(self._validar_entrada), "%P")

        for bf in range(3):
            for bc in range(3):
                bloque = tk.Frame(marco, bg="#263548", padx=2, pady=2)
                bloque.grid(row=bf, column=bc, padx=2, pady=2)

                for lf in range(3):
                    for lc in range(3):
                        f = bf * 3 + lf
                        c = bc * 3 + lc
                        celda = tk.Entry(
                            bloque, textvariable=self.vars[f][c], width=2,
                            justify="center", font=("Segoe UI", 18), relief="flat",
                            bd=0, bg="white", fg="#1d4ed8",
                            validate="key", validatecommand=validar
                        )
                        celda.grid(row=lf, column=lc, padx=1, pady=1, ipadx=3, ipady=6)
                        celda.bind("<KeyRelease>", self._al_escribir)
                        self.celdas[f][c] = celda

        leyenda = tk.Frame(panel_tablero, bg="white")
        leyenda.pack(anchor="center", pady=(10, 0))
        tk.Label(leyenda, text="Dato inicial", fg="#263548", bg="white",
                 font=("Segoe UI", 9, "bold")).pack(side="left", padx=8)
        tk.Label(leyenda, text="Tu respuesta", fg="#2563eb", bg="white",
                 font=("Segoe UI", 9, "bold")).pack(side="left", padx=8)
        tk.Label(leyenda, text="Conflicto", fg="#dc2626", bg="white",
                 font=("Segoe UI", 9, "bold")).pack(side="left", padx=8)

        self.lbl_estado = tk.Label(panel_der, text="", anchor="w", justify="left",
                                   bg="#eef3f8", fg="#334155", padx=11, pady=9,
                                   font=("Segoe UI", 9), wraplength=560)
        self.lbl_estado.pack(fill="x", padx=14, pady=(0, 13))

        self.root.bind("<Control-n>", lambda e: self.nuevo_sudoku())
        self.root.bind("<Control-r>", lambda e: self.resolver_tablero())

    def _boton(self, padre, texto, comando, color="#e2e8f0"):
        claro = color in ("#2563eb", "#0f766e")
        return tk.Button(padre, text=texto, command=comando, bg=color,
                         fg="white" if claro else "#263548",
                         activebackground=color, activeforeground="white" if claro else "#263548",
                         relief="flat", bd=0, cursor="hand2",
                         font=("Segoe UI", 9, "bold"), padx=8, pady=7)

    @staticmethod
    def _validar_entrada(valor):
        return valor == "" or (len(valor) == 1 and valor in "123456789")

    def _al_escribir(self, evento=None):
        self._actualizar_progreso()
        self._pintar_tablero()

    def _leer_tablero(self):
        tablero = []
        for f in range(TAM):
            fila = []
            for c in range(TAM):
                texto = self.vars[f][c].get().strip()
                fila.append(int(texto) if texto else 0)
            tablero.append(fila)
        return tablero

    def _mostrar_tablero(self, tablero, fijas=None):
        if fijas is None:
            fijas = [[valor != 0 for valor in fila] for fila in tablero]

        self.es_fija = [fila[:] for fila in fijas]
        for f in range(TAM):
            for c in range(TAM):
                self.vars[f][c].set(str(tablero[f][c]) if tablero[f][c] else "")

        self._pintar_tablero()
        self._actualizar_progreso()

    def _pintar_tablero(self, conflictos=None, incorrectas=None):
        conflictos = conflictos or set()
        incorrectas = incorrectas or set()

        for f in range(TAM):
            for c in range(TAM):
                celda = self.celdas[f][c]
                if (f, c) in conflictos or (f, c) in incorrectas:
                    fondo, texto = "#fee2e2", "#b91c1c"
                elif self.es_fija[f][c]:
                    fondo, texto = "#e9eef5", "#172b4d"
                elif self.vars[f][c].get():
                    fondo, texto = "#eff6ff", "#1d4ed8"
                else:
                    fondo, texto = "white", "#1d4ed8"

                celda.configure(bg=fondo, fg=texto, insertbackground="#1d4ed8")
                celda.configure(state="readonly" if self.es_fija[f][c] else "normal")

    def _actualizar_progreso(self):
        tablero = self._leer_tablero()
        llenas = sum(1 for fila in tablero for valor in fila if valor != 0)
        self.lbl_progreso.configure(text=f"{llenas} / 81 casillas completadas")
        self.lbl_pistas.configure(text=f"Pistas utilizadas: {self.pistas_usadas}")
        self.lbl_nivel.configure(text=f"Tablero: {self.dificultad_actual}")

    def _actualizar_estado(self, mensaje, tipo="normal"):
        colores = {
            "normal": ("#eef3f8", "#334155"),
            "bien": ("#dcfce7", "#166534"),
            "error": ("#fee2e2", "#991b1b"),
            "aviso": ("#fef3c7", "#92400e")
        }
        fondo, texto = colores.get(tipo, colores["normal"])
        self.lbl_estado.configure(text=mensaje, bg=fondo, fg=texto)

    def _al_cambiar_dificultad(self, evento=None):
        """Genera un tablero nuevo cuando el usuario cambia el nivel."""
        self.nuevo_sudoku()

    def nuevo_sudoku(self):
        nivel = self.var_dificultad.get()
        vacias = self.dificultades[nivel]
        self._actualizar_estado("Generando tablero y comprobando que tenga solucion unica...", "normal")
        self.root.update_idletasks()

        try:
            puzzle, solucion, eliminadas = generar_sudoku(vacias)
        except Exception as error:
            messagebox.showerror("Error", str(error))
            return

        self.solucion = solucion
        self.tablero_original = copiar_tablero(puzzle)
        self.dificultad_actual = nivel
        self.pistas_usadas = 0
        fijas = [[valor != 0 for valor in fila] for fila in puzzle]
        self._mostrar_tablero(puzzle, fijas)
        self._actualizar_estado(
            f"Sudoku {nivel.lower()} generado. Se quitaron {eliminadas} casillas y se verifico que tenga una unica solucion.",
            "bien"
        )

    def comprobar_tablero(self):
        tablero = self._leer_tablero()
        conflictos = conflictos_tablero(tablero)

        if conflictos:
            self._pintar_tablero(conflictos=conflictos)
            self._actualizar_estado(
                f"Hay conflictos en {len(conflictos)} casillas. Revisa filas, columnas y bloques 3 x 3.",
                "error"
            )
            return

        if self.solucion is not None:
            incorrectas = set()
            for f in range(TAM):
                for c in range(TAM):
                    if tablero[f][c] and tablero[f][c] != self.solucion[f][c]:
                        incorrectas.add((f, c))

            if incorrectas:
                self._pintar_tablero(incorrectas=incorrectas)
                self._actualizar_estado("Hay respuestas que no coinciden con la solucion del tablero.", "error")
                return

        vacias = sum(1 for fila in tablero for valor in fila if valor == 0)
        self._pintar_tablero()

        if vacias:
            self._actualizar_estado(f"No hay repeticiones. Todavia faltan {vacias} casillas.", "bien")
        else:
            valido, mensaje = validar_tablero(tablero, completo=True)
            if valido:
                self._actualizar_estado("Sudoku completo y valido. Todas las reglas se cumplen.", "bien")
                messagebox.showinfo("Sudoku completado", "¡Felicidades! El tablero esta resuelto correctamente.")
            else:
                self._actualizar_estado(mensaje, "error")

    def dar_pista(self):
        tablero = self._leer_tablero()
        conflictos = conflictos_tablero(tablero)

        if conflictos:
            self._pintar_tablero(conflictos=conflictos)
            self._actualizar_estado("Corrige primero los numeros repetidos antes de pedir una pista.", "error")
            return

        solucion = copiar_tablero(tablero)
        if not resolver_backtracking(solucion):
            self._actualizar_estado("El tablero actual no tiene solucion.", "error")
            return

        seleccion = buscar_mejor_vacia(tablero)
        if seleccion is None:
            self._actualizar_estado("El tablero ya esta completo.", "bien")
            return

        f, c, opciones = seleccion
        numero = solucion[f][c]
        self.es_fija[f][c] = True
        self.vars[f][c].set(str(numero))
        self.pistas_usadas += 1
        self._pintar_tablero()
        self._actualizar_progreso()
        self._actualizar_estado(
            f"Pista: fila {f + 1}, columna {c + 1}. Coloca el numero {numero}.", "bien"
        )

    def resolver_tablero(self):
        tablero = self._leer_tablero()
        conflictos = conflictos_tablero(tablero)

        if conflictos:
            self._pintar_tablero(conflictos=conflictos)
            self._actualizar_estado("No se puede resolver: hay numeros repetidos.", "error")
            return

        solucion = copiar_tablero(tablero)
        if not resolver_backtracking(solucion):
            self._actualizar_estado("No se encontro una solucion para este tablero.", "error")
            return

        valido, mensaje = validar_tablero(solucion, completo=True)
        if not valido:
            self._actualizar_estado("La solucion calculada no supero la validacion: " + mensaje, "error")
            return

        self.solucion = copiar_tablero(solucion)
        self._mostrar_tablero(solucion, [[True] * TAM for _ in range(TAM)])
        self._actualizar_estado("Tablero resuelto y validado: filas, columnas y bloques cumplen las reglas.", "bien")

    def reiniciar_tablero(self):
        if self.tablero_original is None:
            self.nuevo_sudoku()
            return

        fijas = [[valor != 0 for valor in fila] for fila in self.tablero_original]
        self._mostrar_tablero(self.tablero_original, fijas)
        self.pistas_usadas = 0
        self._actualizar_progreso()
        self._actualizar_estado("Se restauro el tablero inicial.")


def main():
    ventana = tk.Tk()
    SudokuApp(ventana)
    ventana.mainloop()


if __name__ == "__main__":
    main()
