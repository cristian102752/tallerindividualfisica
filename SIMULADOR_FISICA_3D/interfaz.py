"""
interfaz.py
=========================================================================
Interfaz gráfica de escritorio (Tkinter) del simulador.

Orquesta todo el programa:
    * panel de parámetros físicos (las siete variables + opciones avanzadas);
    * botones INICIAR / PAUSAR / REANUDAR / REINICIAR / LIMPIAR TRAYECTORIA;
    * panel de resultados en tiempo real;
    * gráficas en vivo (Matplotlib incrustado);
    * historial de experimentos y ventanas de comparación;
    * comunicación con el escenario 3D de VPython.

La animación se ejecuta con ``after()`` de Tkinter (bucle de ~60 fotogramas por
segundo). Así la ventana nunca se bloquea: se pueden pulsar los botones,
mover los controles y ver las gráficas mientras la esfera se mueve.
=========================================================================
"""

from __future__ import annotations

import math
import threading
import time
import webbrowser
from typing import Any

# ---------------------------------------------------------------------------
# Tkinter (importación tolerante: permite importar el módulo sin pantalla)
# ---------------------------------------------------------------------------
try:  # pragma: no cover - depende del sistema
    import tkinter as tk
    from tkinter import filedialog, font as tkfont, messagebox, ttk

    TKINTER_DISPONIBLE = True
except Exception:  # pragma: no cover
    tk = None  # type: ignore[assignment]
    ttk = None  # type: ignore[assignment]
    messagebox = None  # type: ignore[assignment]
    filedialog = None  # type: ignore[assignment]
    tkfont = None  # type: ignore[assignment]
    TKINTER_DISPONIBLE = False

from matplotlib.figure import Figure

if TKINTER_DISPONIBLE:  # pragma: no cover - depende del sistema
    from matplotlib.backends.backend_tkagg import (
        FigureCanvasTkAgg,
        NavigationToolbar2Tk,
    )
else:  # pragma: no cover
    FigureCanvasTkAgg = None  # type: ignore[assignment]
    NavigationToolbar2Tk = None  # type: ignore[assignment]

import experimentos as registro_mod
import fisica as fis
import graficas as graf
import simulacion_3d as escena3d

__all__ = [
    "AplicacionSimulador",
    "ControlVariable",
    "VentanaGraficas",
    "VentanaComparacion",
    "crear_aplicacion",
    "TKINTER_DISPONIBLE",
]

# Clase base segura (object si no hay Tkinter instalado)
_BaseFrame = ttk.Frame if TKINTER_DISPONIBLE else object
_BaseToplevel = tk.Toplevel if TKINTER_DISPONIBLE else object
_BaseVentana = tk.Tk if TKINTER_DISPONIBLE else object

# ---------------------------------------------------------------------------
# Identidad visual
# ---------------------------------------------------------------------------
FONDO = "#0b1220"
PANEL = "#16213a"
PANEL_ALT = "#1e2b47"
BORDE = "#2b3a55"
TEXTO = "#e6edf7"
TEXTO_SUAVE = "#94a3b8"
ACENTO = "#22d3ee"
ACENTO_SUAVE = "#0e7490"
VIOLETA = "#818cf8"
EXITO = "#34d399"
ALERTA = "#fbbf24"
PELIGRO = "#f87171"

FUENTE = "Segoe UI"
FUENTE_MONO = "Consolas"

# Estados internos de la aplicación
ESTADO_LISTO = "listo"
ESTADO_EJECUTANDO = "ejecutando"
ESTADO_PAUSADO = "pausado"
ESTADO_FINALIZADO = "finalizado"

# Texto que ve el usuario en el panel de resultados
TEXTO_ESTADO = {
    ESTADO_LISTO: "En reposo (listo para iniciar)",
    ESTADO_EJECUTANDO: "En movimiento",
    ESTADO_PAUSADO: "Pausado",
    ESTADO_FINALIZADO: "En reposo (simulación terminada)",
}

COLOR_ESTADO = {
    ESTADO_LISTO: TEXTO_SUAVE,
    ESTADO_EJECUTANDO: EXITO,
    ESTADO_PAUSADO: ALERTA,
    ESTADO_FINALIZADO: ACENTO,
}


# ---------------------------------------------------------------------------
# Control numérico reutilizable (etiqueta + deslizador + caja de texto)
# ---------------------------------------------------------------------------
class ControlVariable(_BaseFrame):
    """
    Control de una variable física: nombre, unidad, deslizador y entrada.

    El usuario puede escribir el valor exacto o arrastrar el deslizador.
    ``get()`` devuelve el valor escrito (fuente de verdad) y ``set()`` fija
    ambos controles a la vez.
    """

    def __init__(
        self,
        maestro: Any,
        etiqueta: str,
        unidad: str,
        minimo: float,
        maximo: float,
        valor: float,
        paso: float = 0.1,
        decimales: int = 2,
        comando: Any = None,
        ayuda: str = "",
    ) -> None:
        super().__init__(maestro, style="Tarjeta.TFrame")
        self._etiqueta = etiqueta
        self._unidad = unidad
        self._minimo = float(minimo)
        self._maximo = float(maximo)
        self._decimales = int(decimales)
        self._paso = float(paso) if paso and paso > 0 else 0.0
        self._comando = comando
        self._valor_previo = float(valor)

        self.var_escala = tk.DoubleVar(value=float(valor))
        self.var_texto = tk.StringVar(value=self._formatear(valor))

        cabecera = ttk.Frame(self, style="Tarjeta.TFrame")
        cabecera.pack(fill="x", pady=(0, 1))
        ttk.Label(cabecera, text=etiqueta, style="Campo.TLabel").pack(side="left")
        ttk.Label(cabecera, text=unidad, style="Unidad.TLabel").pack(side="right")

        fila = ttk.Frame(self, style="Tarjeta.TFrame")
        fila.pack(fill="x")
        self.deslizador = ttk.Scale(
            fila,
            from_=self._minimo,
            to=self._maximo,
            orient="horizontal",
            variable=self.var_escala,
            command=self._al_arrastrar,
        )
        self.deslizador.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.entrada = ttk.Entry(
            fila,
            textvariable=self.var_texto,
            width=8,
            justify="right",
            style="Campo.TEntry",
        )
        self.entrada.pack(side="right")
        self.entrada.bind("<Return>", self._al_escribir)
        self.entrada.bind("<FocusOut>", self._al_escribir)
        self.entrada.bind("<KP_Enter>", self._al_escribir)

        if ayuda:
            ttk.Label(self, text=ayuda, style="Ayuda.TLabel").pack(fill="x", pady=(1, 0))

    # ------------------------------------------------------------------
    @staticmethod
    def _a_numero(texto: str) -> float:
        """Convierte texto a número aceptando coma decimal y espacios."""
        limpio = texto.strip().replace(" ", "").replace(",", ".")
        if not limpio:
            raise ValueError("el campo está vacío.")
        try:
            valor = float(limpio)
        except ValueError as error:
            raise ValueError(
                "debe ser un número, por ejemplo 2.5 (también se admite la coma: 2,5)."
            ) from error
        if not math.isfinite(valor):
            raise ValueError("debe ser un número finito.")
        return valor

    def _formatear(self, valor: float) -> str:
        return f"{valor:.{self._decimales}f}"

    # ------------------------------------------------------------------
    def _al_arrastrar(self, _valor: str) -> None:
        """Actualiza la caja de texto mientras se mueve el deslizador."""
        valor = float(self.var_escala.get())
        if self._paso:
            valor = round(valor / self._paso) * self._paso
        self.var_texto.set(self._formatear(valor))
        self._valor_previo = valor
        if self._comando is not None:
            self._comando(valor)

    def _al_escribir(self, _evento: Any = None) -> None:
        """Valida el número escrito por el usuario."""
        try:
            valor = self._a_numero(self.var_texto.get())
        except ValueError as error:
            messagebox.showerror(
                "Valor no válido",
                f"{self._etiqueta}: {error}\n\nEscriba un número, por ejemplo "
                f"{self._formatear(self._valor_previo)}.",
                parent=self.winfo_toplevel(),
            )
            self.var_texto.set(self._formatear(self._valor_previo))
            return

        if valor < self._minimo or valor > self._maximo:
            messagebox.showwarning(
                "Valor fuera del rango del deslizador",
                f"{self._etiqueta} debe estar entre {self._minimo:g} y "
                f"{self._maximo:g} {self._unidad}.\n\n"
                "Si escribió un valor extremo, el simulador lo revisará al "
                "iniciar la simulación.",
                parent=self.winfo_toplevel(),
            )

        self.var_texto.set(self._formatear(valor))
        self._valor_previo = valor
        try:
            self.var_escala.set(valor)
        except Exception:  # pragma: no cover - el deslizador recorta el valor
            pass
        if self._comando is not None:
            self._comando(valor)

    # ------------------------------------------------------------------
    def get(self) -> float:
        """Valor actual escrito por el usuario (lanza ValueError si no válido)."""
        return self._a_numero(self.var_texto.get())

    def set(self, valor: float) -> None:
        self._valor_previo = float(valor)
        self.var_texto.set(self._formatear(valor))
        try:
            self.var_escala.set(float(valor))
        except Exception:  # pragma: no cover
            pass


# ---------------------------------------------------------------------------
# Ventana con las gráficas completas de una simulación
# ---------------------------------------------------------------------------
class VentanaGraficas(_BaseToplevel):
    """Ventana independiente con las cinco gráficas + energía cinética."""

    def __init__(self, maestro: Any, resultado: fis.ResultadoSimulacion, etiqueta: str = "Simulación") -> None:
        super().__init__(maestro)
        self.title(f"Gráficas completas · {etiqueta}")
        self.configure(bg=FONDO)
        self.geometry("1140x820")
        self.minsize(900, 640)
        self._resultado = resultado
        self._etiqueta = etiqueta

        barra = tk.Frame(self, bg=PANEL, height=44)
        barra.pack(fill="x")
        tk.Label(
            barra,
            text=f"  {etiqueta}  ·  {resultado.formula_horizontal}",
            bg=PANEL,
            fg=TEXTO,
            font=(FUENTE, 10),
        ).pack(side="left", pady=10)
        ttk.Button(barra, text="Guardar PNG", style="Acento.TButton",
                   command=self._guardar).pack(side="right", padx=6, pady=7)
        ttk.Button(barra, text="Cerrar", command=self.destroy).pack(side="right", padx=6, pady=7)

        self.figura = graf.crear_figura_simulacion(resultado, titulo=f"{etiqueta} · {etiqueta_parametros(resultado)}")
        self._incrustar(self.figura)

    # ------------------------------------------------------------------
    def _incrustar(self, figura: Figure) -> None:
        contenedor = tk.Frame(self, bg="white")
        contenedor.pack(fill="both", expand=True, padx=8, pady=8)
        self.canvas = FigureCanvasTkAgg(figura, master=contenedor)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        barra_herr = tk.Frame(contenedor, bg="white")
        barra_herr.pack(fill="x")
        self.barra = NavigationToolbar2Tk(self.canvas, barra_herr)
        self.barra.update()

    def _guardar(self) -> None:
        destino = filedialog.asksaveasfilename(
            parent=self,
            title="Guardar gráficas",
            defaultextension=".png",
            initialfile="graficas_simulacion.png",
            filetypes=[("Imagen PNG", "*.png"), ("Todos los archivos", "*.*")],
        )
        if not destino:
            return
        try:
            graf.guardar_figura(self.figura, destino)
            messagebox.showinfo("Gráficas guardadas", f"Imagen guardada en:\n{destino}", parent=self)
        except Exception as error:  # pragma: no cover
            messagebox.showerror("No se pudo guardar", str(error), parent=self)


def etiqueta_parametros(resultado: fis.ResultadoSimulacion) -> str:
    """Texto corto con los parámetros principales de una simulación."""
    p = resultado.parametros
    return (
        f"m={p.masa:g} kg · v₀={p.velocidad_inicial:g} m/s · F={p.fuerza_aplicada:g} N · "
        f"g={p.gravedad:g} m/s² · h₀={p.altura_inicial:g} m · t={p.tiempo_simulacion:g} s"
    )


# ---------------------------------------------------------------------------
# Ventana de comparación de experimentos
# ---------------------------------------------------------------------------
class VentanaComparacion(_BaseToplevel):
    """Tabla + gráficas comparativas de dos o más experimentos."""

    def __init__(self, maestro: Any, seleccionados: list[Any]) -> None:
        super().__init__(maestro)
        self.title("Comparación de experimentos")
        self.configure(bg=FONDO)
        self.geometry("1180x880")
        self.minsize(980, 700)

        self._experimentos = seleccionados
        self._resultados = [registro_mod.resultado_de(e) for e in seleccionados]
        self._etiquetas = [f"Exp. {e.numero}" for e in seleccionados]

        # ------------------------------- cabecera
        cabecera = tk.Frame(self, bg=PANEL, height=44)
        cabecera.pack(fill="x")
        tk.Label(
            cabecera,
            text=f"  Comparación de {len(seleccionados)} experimentos",
            bg=PANEL,
            fg=ACENTO,
            font=(FUENTE, 11, "bold"),
        ).pack(side="left", pady=10)
        ttk.Button(cabecera, text="Guardar PNG", style="Acento.TButton",
                   command=self._guardar).pack(side="right", padx=6, pady=7)
        ttk.Button(cabecera, text="Cerrar", command=self.destroy).pack(side="right", padx=6, pady=7)

        # -------------------------------- tabla
        marco_tabla = tk.Frame(self, bg=FONDO)
        marco_tabla.pack(fill="x", padx=10, pady=(10, 4))
        columnas = [clave for clave, _ in registro_mod.COLUMNAS_TABLA]
        tabla = ttk.Treeview(marco_tabla, columns=columnas, show="headings", height=min(8, len(seleccionados)))
        for clave, titulo in registro_mod.COLUMNAS_TABLA:
            tabla.heading(clave, text=titulo)
            tabla.column(clave, width=110, anchor="center")
        tabla.column("numero", width=60)
        for experimento in seleccionados:
            tabla.insert("", "end", values=experimento.fila_tabla())
        tabla.pack(fill="x")

        # ------------------------------ pestañas
        libreta = ttk.Notebook(self)
        libreta.pack(fill="both", expand=True, padx=10, pady=(6, 10))
        self.libreta = libreta
        self._figuras: list[Figure] = []

        self.figura_curvas = graf.crear_figura_comparacion(self._resultados, self._etiquetas)
        self.canvas_curvas = self._nueva_pestana(libreta, self.figura_curvas, "Curvas comparadas")

        self.figura_barras = graf.crear_figura_resumen(self._resultados, self._etiquetas)
        self.canvas_barras = self._nueva_pestana(libreta, self.figura_barras, "Resumen en barras")

        self._pestana_actual = "curvas"

    # ------------------------------------------------------------------
    def _nueva_pestana(self, libreta: Any, figura: Figure, titulo: str) -> Any:
        marco = tk.Frame(libreta, bg="white")
        libreta.add(marco, text=f"  {titulo}  ")
        self._figuras.append(figura)
        canvas = FigureCanvasTkAgg(figura, master=marco)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
        barra = tk.Frame(marco, bg="white")
        barra.pack(fill="x")
        barra_herr = NavigationToolbar2Tk(canvas, barra)
        barra_herr.update()
        return canvas

    def _guardar(self) -> None:
        destino = filedialog.asksaveasfilename(
            parent=self,
            title="Guardar comparación",
            defaultextension=".png",
            initialfile="comparacion_experimentos.png",
            filetypes=[("Imagen PNG", "*.png"), ("Todos los archivos", "*.*")],
        )
        if not destino:
            return
        try:
            indice = self.libreta.index("current")
            figura = self._figuras[max(0, min(indice, len(self._figuras) - 1))]
            graf.guardar_figura(figura, destino)
            messagebox.showinfo("Imagen guardada", f"Guardada en:\n{destino}", parent=self)
        except Exception as error:  # pragma: no cover
            messagebox.showerror("No se pudo guardar", str(error), parent=self)


# ---------------------------------------------------------------------------
# Carga de la escena 3D en segundo plano
# ---------------------------------------------------------------------------
class CargadorEscena3D:
    """
    Crea la escena VPython en un hilo aparte.

    Importar VPython abre el navegador y **espera** a que la página se
    conecte. Si eso ocurriera en el hilo principal, la ventana se congelaría
    varios segundos (o para siempre si el navegador no abre). Con este
    cargador la interfaz aparece de inmediato y la escena se incorpora
    cuando está disponible.
    """

    TIEMPO_MAXIMO = 30.0    # segundos tras los cuales se avisa del problema

    def __init__(self, preferir_3d: bool = True) -> None:
        self._candado = threading.Lock()
        self._escenario: escena3d.Escenario3DBase = escena3d.EscenarioSin3D(
            "Iniciando la escena 3D…"
        )
        self._inicio = time.perf_counter()
        self.estado = "iniciando" if preferir_3d else "omitido"
        self._hilo: threading.Thread | None = None
        if preferir_3d:
            self._hilo = threading.Thread(
                target=self._trabajar, name="escena-vpython", daemon=True
            )
            self._hilo.start()

    # ------------------------------------------------------------------
    def _trabajar(self) -> None:
        try:
            escenario = escena3d.crear_escenario(preferir_3d=True)
            with self._candado:
                self._escenario = escenario
                self.estado = "listo" if escenario.disponible else "fallido"
        except Exception as error:  # pragma: no cover - depende del equipo
            with self._candado:
                self._escenario = escena3d.EscenarioSin3D(str(error))
                self.estado = "fallido"

    # ------------------------------------------------------------------
    @property
    def escenario(self) -> "escena3d.Escenario3DBase":
        with self._candado:
            return self._escenario

    @property
    def listo(self) -> bool:
        return self.estado == "listo"

    @property
    def fallido(self) -> bool:
        return self.estado in ("fallido", "omitido")

    def segundos_esperando(self) -> float:
        return time.perf_counter() - self._inicio


# ---------------------------------------------------------------------------
# Aplicación principal
# ---------------------------------------------------------------------------
class AplicacionSimulador(_BaseVentana):  # type: ignore[misc]
    """Ventana principal del simulador."""

    # Rangos de los deslizadores (coherentes con fisica.LIMITES)
    DEF_CONTROLES: dict[str, dict[str, Any]] = {
        "masa": dict(etiqueta="Masa", unidad="kg", minimo=0.01, maximo=100.0,
                     valor=2.0, paso=0.1, decimales=2,
                     ayuda="Debe ser mayor que cero. Una masa mayor reduce la aceleración producida por la fuerza."),
        "velocidad_inicial": dict(etiqueta="Velocidad inicial", unidad="m/s", minimo=-30.0, maximo=60.0,
                                  valor=3.0, paso=0.1, decimales=2,
                                  ayuda="Puede ser positiva (hacia la derecha), negativa o cero."),
        "aceleracion_configurada": dict(etiqueta="Aceleración configurada", unidad="m/s²", minimo=-15.0, maximo=15.0,
                                        valor=0.0, paso=0.1, decimales=2,
                                        ayuda="Aceleración horizontal adicional, independiente de la fuerza."),
        "fuerza_aplicada": dict(etiqueta="Fuerza aplicada", unidad="N", minimo=-100.0, maximo=100.0,
                                valor=4.0, paso=0.1, decimales=2,
                                ayuda="Produce una aceleración igual a F / m (segunda ley de Newton)."),
        "gravedad": dict(etiqueta="Gravedad", unidad="m/s²", minimo=0.0, maximo=30.0,
                         valor=9.81, paso=0.01, decimales=2,
                         ayuda="Aceleración gravitatoria. En la Tierra: 9.81 m/s²."),
        "tiempo_simulacion": dict(etiqueta="Tiempo de simulación", unidad="s", minimo=0.1, maximo=20.0,
                                  valor=5.0, paso=0.1, decimales=1,
                                  ayuda="Duración máxima de la simulación (termina antes si el cuerpo toca el suelo)."),
        "altura_inicial": dict(etiqueta="Altura inicial", unidad="m", minimo=0.0, maximo=60.0,
                               valor=10.0, paso=0.1, decimales=2,
                               ayuda="Altura desde la que empieza el movimiento vertical."),
        "velocidad_vertical_inicial": dict(etiqueta="Velocidad vertical inicial (opcional)", unidad="m/s",
                                           minimo=-20.0, maximo=20.0, valor=0.0, paso=0.1, decimales=2,
                                           ayuda="Opcional. 0 = caída libre clásica."),
        "posicion_inicial_x": dict(etiqueta="Posición inicial X (opcional)", unidad="m",
                                   minimo=-30.0, maximo=30.0, valor=0.0, paso=0.1, decimales=2,
                                   ayuda="Opcional. Punto de partida horizontal del cuerpo."),
    }

    def __init__(self, preferir_3d: bool = True) -> None:
        super().__init__()
        self._configurar_ventana()
        self._configurar_estilos()

        # ------------------------------ estado de la simulación
        self.estado: str = ESTADO_LISTO
        self.modelo: fis.ModeloMovimiento | None = None
        self.resultado: fis.ResultadoSimulacion | None = None
        self.t_sim: float = 0.0
        self._after_id: str | None = None
        self._ultimo_tick: float = 0.0
        self._frames: int = 0
        self._intervalo_ms: int = 16
        self.controles: dict[str, ControlVariable] = {}

        # ------------------------------ historial y escena 3D
        self.registro = registro_mod.RegistroExperimentos()
        self.cargador_3d = CargadorEscena3D(preferir_3d=preferir_3d)
        self.grafica_viva = graf.GraficaTiempoReal()

        # ------------------------------ construcción de la interfaz
        self._crear_menu()
        self._crear_encabezado()
        self._crear_barra_estado()
        self._crear_historial_panel()
        self._crear_cuerpo()
        self._cargar_historial()

        self._actualizar_botones()
        self._refrescar_resultados_iniciales()
        self._mostrar_estado_3d()
        self._mensaje("Configure las variables físicas y pulse INICIAR SIMULACIÓN.")

        self.protocol("WM_DELETE_WINDOW", self._al_cerrar)
        self._atajos_teclado()
        self._escena_incorporada = False
        self._revisar_escena_3d()

    # ------------------------------------------------------------------
    # Construcción: ventana y estilos
    # ------------------------------------------------------------------
    def _configurar_ventana(self) -> None:
        self.title("Simulador 3D de Física · Movimiento y Caída Libre · SENA ADSO")
        self.geometry("1400x920")
        self.minsize(1200, 760)
        self.configure(bg=FONDO)
        try:
            self.tk.call("tk", "scaling", 1.15)
        except Exception:  # pragma: no cover
            pass

        # Fuentes disponibles en el equipo
        global FUENTE, FUENTE_MONO
        try:
            familias = set(tkfont.families(self))
            if "Segoe UI" not in familias:
                FUENTE = "Helvetica" if "Helvetica" in familias else "TkDefaultFont"
            if "Consolas" not in familias:
                FUENTE_MONO = "Courier New" if "Courier New" in familias else "TkFixedFont"
        except Exception:  # pragma: no cover
            pass

    def _configurar_estilos(self) -> None:
        estilo = ttk.Style(self)
        try:
            estilo.theme_use("clam")
        except Exception:  # pragma: no cover
            pass

        estilo.configure(".", background=FONDO, foreground=TEXTO, font=(FUENTE, 9))
        estilo.configure("TFrame", background=FONDO)
        estilo.configure("Tarjeta.TFrame", background=PANEL)
        estilo.configure("TLabel", background=PANEL, foreground=TEXTO, font=(FUENTE, 9))
        estilo.configure("Titulo.TLabel", background=FONDO, foreground="#f8fafc", font=(FUENTE, 18, "bold"))
        estilo.configure("Subtitulo.TLabel", background=FONDO, foreground=TEXTO_SUAVE, font=(FUENTE, 9))
        estilo.configure("Marca.TLabel", background=FONDO, foreground=ACENTO, font=(FUENTE, 9, "bold"))
        estilo.configure("Seccion.TLabel", background=PANEL, foreground=ACENTO, font=(FUENTE, 9, "bold"))
        estilo.configure("Campo.TLabel", background=PANEL, foreground=TEXTO, font=(FUENTE, 9))
        estilo.configure("Unidad.TLabel", background=PANEL, foreground=TEXTO_SUAVE, font=(FUENTE, 8))
        estilo.configure("Ayuda.TLabel", background=PANEL, foreground="#7c8ba5", font=(FUENTE, 7))
        estilo.configure("Clave.TLabel", background=PANEL, foreground=TEXTO_SUAVE, font=(FUENTE, 9))
        estilo.configure("Valor.TLabel", background=PANEL, foreground="#f8fafc", font=(FUENTE_MONO, 10, "bold"))
        estilo.configure("Estado.TLabel", background=PANEL_ALT, foreground=EXITO, font=(FUENTE, 9, "bold"))

        estilo.configure(
            "TButton",
            background=PANEL_ALT,
            foreground=TEXTO,
            borderwidth=0,
            focusthickness=0,
            padding=(10, 6),
            font=(FUENTE, 9),
        )
        estilo.map(
            "TButton",
            background=[("pressed", "#0f1a2e"), ("active", "#2a3c5f")],
            foreground=[("disabled", "#5b6b85")],
        )
        estilo.configure(
            "Acento.TButton",
            background=ACENTO,
            foreground="#04252b",
            font=(FUENTE, 10, "bold"),
            padding=(12, 8),
        )
        estilo.map("Acento.TButton", background=[("active", "#67e8f9"), ("pressed", "#0891b2")])
        estilo.configure(
            "Peligro.TButton",
            background="#7f1d1d",
            foreground="#fee2e2",
            font=(FUENTE, 9),
        )
        estilo.map("Peligro.TButton", background=[("active", "#991b1b")])
        estilo.configure(
            "Acento.TCheckbutton",
            background=PANEL,
            foreground=TEXTO,
            font=(FUENTE, 9),
        )
        estilo.map("Acento.TCheckbutton", background=[("active", PANEL)])

        estilo.configure(
            "Campo.TEntry",
            fieldbackground=PANEL_ALT,
            foreground=TEXTO,
            insertcolor=ACENTO,
            bordercolor=BORDE,
            lightcolor=BORDE,
            darkcolor=BORDE,
            padding=3,
        )
        estilo.configure(
            "TEntry",
            fieldbackground=PANEL_ALT,
            foreground=TEXTO,
            insertcolor=ACENTO,
        )
        estilo.configure(
            "Horizontal.TScale",
            background=PANEL,
            troughcolor="#0d1729",
            bordercolor=PANEL,
            lightcolor=ACENTO,
            darkcolor=ACENTO,
        )
        estilo.configure(
            "TCombobox",
            fieldbackground=PANEL_ALT,
            background=PANEL_ALT,
            foreground=TEXTO,
            arrowcolor=ACENTO,
            bordercolor=BORDE,
            padding=3,
        )
        self.option_add("*TCombobox*Listbox.background", PANEL_ALT)
        self.option_add("*TCombobox*Listbox.foreground", TEXTO)
        self.option_add("*TCombobox*Listbox.selectBackground", ACENTO)
        self.option_add("*TCombobox*Listbox.selectForeground", "#04252b")

        estilo.configure(
            "Treeview",
            background=PANEL,
            fieldbackground=PANEL,
            foreground=TEXTO,
            rowheight=23,
            bordercolor=BORDE,
            font=(FUENTE, 9),
        )
        estilo.map("Treeview", background=[("selected", ACENTO_SUAVE)], foreground=[("selected", "#f0fdff")])
        estilo.configure(
            "Treeview.Heading",
            background=PANEL_ALT,
            foreground="#cbd5e1",
            font=(FUENTE, 8, "bold"),
            relief="flat",
        )
        estilo.map("Treeview.Heading", background=[("active", "#2a3c5f")])
        estilo.configure("TScrollbar", background=PANEL_ALT, troughcolor=FONDO, bordercolor=FONDO, arrowcolor=TEXTO_SUAVE)
        estilo.configure("TNotebook", background=FONDO, borderwidth=0)
        estilo.configure("TNotebook.Tab", background=PANEL_ALT, foreground=TEXTO_SUAVE, padding=(14, 6))
        estilo.map("TNotebook.Tab", background=[("selected", PANEL)], foreground=[("selected", ACENTO)])

    # ------------------------------------------------------------------
    # Menú
    # ------------------------------------------------------------------
    def _crear_menu(self) -> None:
        barra = tk.Menu(self, tearoff=0, bg=PANEL, fg=TEXTO, activebackground=ACENTO_SUAVE, activeforeground="white")
        archivo = tk.Menu(barra, tearoff=0, bg=PANEL, fg=TEXTO, activebackground=ACENTO_SUAVE, activeforeground="white")
        archivo.add_command(label="Exportar historial a CSV…", command=self.exportar_csv)
        archivo.add_command(label="Guardar gráficas de la simulación…", command=self.ver_graficas)
        archivo.add_separator()
        archivo.add_command(label="Salir", command=self._al_cerrar)
        barra.add_cascade(label="Archivo", menu=archivo)

        ver = tk.Menu(barra, tearoff=0, bg=PANEL, fg=TEXTO, activebackground=ACENTO_SUAVE, activeforeground="white")
        ver.add_command(label="Gráficas completas (F7)", command=self.ver_graficas)
        ver.add_command(label="Comparar experimentos (F8)", command=self.comparar_seleccionados)
        ver.add_command(label="Comparar todos los experimentos", command=self.comparar_todos)
        barra.add_cascade(label="Ver", menu=ver)

        simulacion = tk.Menu(barra, tearoff=0, bg=PANEL, fg=TEXTO, activebackground=ACENTO_SUAVE, activeforeground="white")
        simulacion.add_command(label="Iniciar (F5)", command=self.iniciar_simulacion)
        simulacion.add_command(label="Pausar / Reanudar (Espacio)", command=self.alternar_pausa)
        simulacion.add_command(label="Reiniciar (F6)", command=self.reiniciar_simulacion)
        simulacion.add_command(label="Limpiar trayectoria", command=self.limpiar_trayectoria)
        barra.add_cascade(label="Simulación", menu=simulacion)

        ayuda = tk.Menu(barra, tearoff=0, bg=PANEL, fg=TEXTO, activebackground=ACENTO_SUAVE, activeforeground="white")
        ayuda.add_command(label="Cómo usar el simulador", command=self.mostrar_ayuda)
        ayuda.add_command(label="Acerca de…", command=self.mostrar_acerca)
        barra.add_cascade(label="Ayuda", menu=ayuda)

        self.configure(menu=barra)

    def _atajos_teclado(self) -> None:
        self.bind("<F5>", lambda _e: self.iniciar_simulacion())
        self.bind("<F6>", lambda _e: self.reiniciar_simulacion())
        self.bind("<F7>", lambda _e: self.ver_graficas())
        self.bind("<F8>", lambda _e: self.comparar_seleccionados())
        self.bind("<space>", self._atajo_espacio)

    def _atajo_espacio(self, evento: Any) -> None:
        if isinstance(evento.widget, (ttk.Entry, ttk.Combobox)):
            return
        self.alternar_pausa()

    # ------------------------------------------------------------------
    # Encabezado
    # ------------------------------------------------------------------
    def _crear_encabezado(self) -> None:
        marco = tk.Frame(self, bg=FONDO)
        marco.pack(fill="x", padx=16, pady=(12, 6))

        izquierda = tk.Frame(marco, bg=FONDO)
        izquierda.pack(side="left")
        tk.Label(
            izquierda,
            text="SIMULADOR 3D DE FÍSICA",
            bg=FONDO,
            fg="#f8fafc",
            font=(FUENTE, 20, "bold"),
        ).pack(anchor="w")
        tk.Label(
            izquierda,
            text="Movimiento de los cuerpos y caída libre  ·  Análisis y Desarrollo de Software (ADSO)",
            bg=FONDO,
            fg=TEXTO_SUAVE,
            font=(FUENTE, 9),
        ).pack(anchor="w")

        derecha = tk.Frame(marco, bg=FONDO)
        derecha.pack(side="right")
        self.etiqueta_3d = tk.Label(
            derecha,
            text="Escena 3D",
            bg=PANEL,
            fg=TEXTO_SUAVE,
            font=(FUENTE, 8),
            padx=10,
            pady=5,
        )
        self.etiqueta_3d.pack(side="right")
        tk.Label(
            derecha,
            text="SENA · Física aplicada  ",
            bg=FONDO,
            fg=ACENTO,
            font=(FUENTE, 9, "bold"),
        ).pack(side="right")

    # ------------------------------------------------------------------
    # Barra de estado inferior
    # ------------------------------------------------------------------
    def _crear_barra_estado(self) -> None:
        barra = tk.Frame(self, bg=PANEL, height=26)
        barra.pack(side="bottom", fill="x")
        self.etiqueta_mensaje = tk.Label(
            barra,
            text="",
            bg=PANEL,
            fg=TEXTO_SUAVE,
            font=(FUENTE, 8),
            anchor="w",
            padx=12,
        )
        self.etiqueta_mensaje.pack(side="left", fill="x", expand=True)
        self.etiqueta_url = tk.Label(
            barra,
            text="",
            bg=PANEL,
            fg="#64748b",
            font=(FUENTE, 8),
            padx=12,
        )
        self.etiqueta_url.pack(side="right")

    # ------------------------------------------------------------------
    # Panel de historial (franja inferior)
    # ------------------------------------------------------------------
    def _crear_historial_panel(self) -> None:
        contenedor = tk.Frame(self, bg=FONDO)
        contenedor.pack(side="bottom", fill="x", padx=16, pady=(6, 8))

        cabecera = tk.Frame(contenedor, bg=FONDO)
        cabecera.pack(fill="x")
        tk.Label(
            cabecera,
            text="HISTORIAL DE EXPERIMENTOS",
            bg=FONDO,
            fg=ACENTO,
            font=(FUENTE, 9, "bold"),
        ).pack(side="left")
        tk.Label(
            cabecera,
            text="   (Ctrl + clic para seleccionar varios y compararlos)",
            bg=FONDO,
            fg="#64748b",
            font=(FUENTE, 8),
        ).pack(side="left")

        acciones = tk.Frame(cabecera, bg=FONDO)
        acciones.pack(side="right")
        ttk.Button(acciones, text="Comparar seleccionados", command=self.comparar_seleccionados).pack(side="left", padx=3)
        ttk.Button(acciones, text="Comparar todos", command=self.comparar_todos).pack(side="left", padx=3)
        ttk.Button(acciones, text="Ver gráficas", command=self.ver_graficas).pack(side="left", padx=3)
        ttk.Button(acciones, text="Exportar CSV", command=self.exportar_csv).pack(side="left", padx=3)
        ttk.Button(acciones, text="Borrar historial", style="Peligro.TButton",
                   command=self.limpiar_historial).pack(side="left", padx=(3, 0))

        marco_tabla = tk.Frame(contenedor, bg=PANEL, highlightbackground=BORDE, highlightthickness=1)
        marco_tabla.pack(fill="x", pady=(4, 0))

        columnas = [clave for clave, _ in registro_mod.COLUMNAS_TABLA]
        self.tabla = ttk.Treeview(
            marco_tabla,
            columns=columnas,
            show="headings",
            height=5,
            selectmode="extended",
        )
        for clave, titulo in registro_mod.COLUMNAS_TABLA:
            self.tabla.heading(clave, text=titulo, anchor="center")
            ancho = 95 if clave in ("desplazamiento_horizontal",) else 88
            self.tabla.column(clave, width=ancho, anchor="center", stretch=True)
        self.tabla.column("numero", width=58, stretch=False)

        barra = ttk.Scrollbar(marco_tabla, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=barra.set)
        self.tabla.pack(side="left", fill="both", expand=True)
        barra.pack(side="right", fill="y")
        self.tabla.bind("<Double-1>", lambda _e: self.ver_graficas())

    # ------------------------------------------------------------------
    # Cuerpo (controles | escena + gráficas | resultados)
    # ------------------------------------------------------------------
    def _crear_cuerpo(self) -> None:
        cuerpo = tk.Frame(self, bg=FONDO)
        cuerpo.pack(side="top", fill="both", expand=True, padx=16, pady=(4, 4))
        cuerpo.columnconfigure(0, weight=0, minsize=392)
        cuerpo.columnconfigure(1, weight=1)
        cuerpo.columnconfigure(2, weight=0, minsize=342)
        cuerpo.rowconfigure(0, weight=1)

        self._crear_panel_controles(cuerpo)
        self._crear_panel_central(cuerpo)
        self._crear_panel_resultados(cuerpo)

    # ------------------------------ tarjeta ---------------------------------
    def _tarjeta(self, padre: Any, titulo: str, subtitulo: str = "") -> tuple[Any, Any]:
        marco = tk.Frame(padre, bg=PANEL, highlightbackground=BORDE, highlightthickness=1)
        cabecera = tk.Frame(marco, bg=PANEL)
        cabecera.pack(fill="x", padx=12, pady=(9, 2))
        tk.Label(cabecera, text=titulo, bg=PANEL, fg=ACENTO, font=(FUENTE, 9, "bold")).pack(side="left")
        if subtitulo:
            tk.Label(cabecera, text=subtitulo, bg=PANEL, fg=TEXTO_SUAVE, font=(FUENTE, 8)).pack(side="right")
        interior = tk.Frame(marco, bg=PANEL)
        interior.pack(fill="both", expand=True, padx=12, pady=(2, 10))
        return marco, interior

    # ------------------------------ controles -------------------------------
    def _crear_panel_controles(self, padre: Any) -> None:
        contenedor = tk.Frame(padre, bg=FONDO)
        contenedor.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        contenedor.rowconfigure(0, weight=1)
        contenedor.columnconfigure(0, weight=1)

        lienzo = tk.Canvas(contenedor, bg=FONDO, highlightthickness=0)
        barra = ttk.Scrollbar(contenedor, orient="vertical", command=lienzo.yview)
        lienzo.configure(yscrollcommand=barra.set)
        barra.grid(row=0, column=1, sticky="ns")
        lienzo.grid(row=0, column=0, sticky="nsew")

        interior = tk.Frame(lienzo, bg=FONDO)
        ventana = lienzo.create_window((0, 0), window=interior, anchor="nw")
        interior.bind("<Configure>", lambda _e: lienzo.configure(scrollregion=lienzo.bbox("all")))
        lienzo.bind("<Configure>", lambda e: lienzo.itemconfigure(ventana, width=e.width))
        lienzo.bind("<Enter>", lambda _e: lienzo.bind_all("<MouseWheel>", lambda ev: lienzo.yview_scroll(int(-ev.delta / 120), "units")))
        lienzo.bind("<Leave>", lambda _e: lienzo.unbind_all("<MouseWheel>"))

        # ---------------------------------------------- parámetros físicos
        marco, contenido = self._tarjeta(interior, "PARÁMETROS FÍSICOS", "7 variables")
        marco.pack(fill="x", pady=(0, 10))

        for clave, definicion in self.DEF_CONTROLES.items():
            control = ControlVariable(
                contenido,
                etiqueta=definicion["etiqueta"],
                unidad=definicion["unidad"],
                minimo=definicion["minimo"],
                maximo=definicion["maximo"],
                valor=definicion["valor"],
                paso=definicion["paso"],
                decimales=definicion["decimales"],
                ayuda=definicion.get("ayuda", ""),
            )
            control.pack(fill="x", pady=(0, 6))
            self.controles[clave] = control

        # ------------------------------------------- experimentos de ejemplo
        marco_ej, contenido_ej = self._tarjeta(interior, "EXPERIMENTOS DE EJEMPLO")
        marco_ej.pack(fill="x", pady=(0, 10))
        ejemplos = [
            ("Experimento 1 (2 kg)", "ejemplo_1"),
            ("Experimento 2 (10 kg)", "ejemplo_2"),
            ("Caída libre vertical", "caida_libre"),
            ("Lanzamiento horizontal", "lanzamiento"),
        ]
        for texto, clave in ejemplos:
            ttk.Button(
                contenido_ej, text=texto, command=lambda c=clave: self._aplicar_preset(c)
            ).pack(fill="x", pady=2)

        # --------------------------------------------------------- controles
        marco_ctl, contenido_ctl = self._tarjeta(interior, "CONTROLES DE LA SIMULACIÓN")
        marco_ctl.pack(fill="x", pady=(0, 10))

        self.btn_iniciar = ttk.Button(
            contenido_ctl, text="▶  INICIAR SIMULACIÓN", style="Acento.TButton",
            command=self.iniciar_simulacion,
        )
        self.btn_iniciar.pack(fill="x", pady=(0, 6))

        fila1 = tk.Frame(contenido_ctl, bg=PANEL)
        fila1.pack(fill="x", pady=2)
        self.btn_pausar = ttk.Button(fila1, text="❚❚  Pausar", command=self.pausar_simulacion)
        self.btn_pausar.pack(side="left", fill="x", expand=True, padx=(0, 3))
        self.btn_reanudar = ttk.Button(fila1, text="▶  Reanudar", command=self.reanudar_simulacion)
        self.btn_reanudar.pack(side="left", fill="x", expand=True, padx=(3, 0))

        fila2 = tk.Frame(contenido_ctl, bg=PANEL)
        fila2.pack(fill="x", pady=2)
        self.btn_reiniciar = ttk.Button(fila2, text="⟲  Reiniciar", command=self.reiniciar_simulacion)
        self.btn_reiniciar.pack(side="left", fill="x", expand=True, padx=(0, 3))
        self.btn_limpiar = ttk.Button(fila2, text="✦  Limpiar trayectoria", command=self.limpiar_trayectoria)
        self.btn_limpiar.pack(side="left", fill="x", expand=True, padx=(3, 0))

        self.var_guardar = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            contenido_ctl,
            text="Guardar el experimento al finalizar",
            variable=self.var_guardar,
            style="Acento.TCheckbutton",
        ).pack(anchor="w", pady=(6, 0))

        # ------------------------------------------- opciones de reproducción
        marco_op, contenido_op = self._tarjeta(interior, "REPRODUCCIÓN Y CÁMARA")
        marco_op.pack(fill="x", pady=(0, 4))

        fila_vel = tk.Frame(contenido_op, bg=PANEL)
        fila_vel.pack(fill="x", pady=(0, 4))
        tk.Label(fila_vel, text="Velocidad de reproducción", bg=PANEL, fg=TEXTO, font=(FUENTE, 8)).pack(anchor="w")
        self.var_velocidad = tk.DoubleVar(value=1.0)
        self.escala_velocidad = ttk.Scale(
            contenido_op, from_=0.1, to=3.0, orient="horizontal", variable=self.var_velocidad
        )
        self.escala_velocidad.pack(fill="x")
        self.etiqueta_velocidad = tk.Label(
            contenido_op, text="1.0×", bg=PANEL, fg=TEXTO_SUAVE, font=(FUENTE, 8)
        )
        self.etiqueta_velocidad.pack(anchor="e")
        self.var_velocidad.trace_add("write", lambda *_: self.etiqueta_velocidad.configure(
            text=f"{self.var_velocidad.get():.1f}×"
        ))

        tk.Label(contenido_op, text="Vista de la cámara 3D", bg=PANEL, fg=TEXTO, font=(FUENTE, 8)).pack(anchor="w", pady=(6, 2))
        self.var_camara = tk.StringVar(value=list(escena3d.MODOS_CAMARA.values())[0])
        self.combo_camara = ttk.Combobox(
            contenido_op,
            textvariable=self.var_camara,
            values=list(escena3d.MODOS_CAMARA.values()),
            state="readonly",
        )
        self.combo_camara.pack(fill="x")
        self.combo_camara.bind("<<ComboboxSelected>>", self._al_cambiar_camara)

    # ------------------------------ centro --------------------------------
    def _crear_panel_central(self, padre: Any) -> None:
        contenedor = tk.Frame(padre, bg=FONDO)
        contenedor.grid(row=0, column=1, sticky="nsew", padx=(0, 12))
        contenedor.rowconfigure(1, weight=1)
        contenedor.columnconfigure(0, weight=1)

        # ------------------------------------------------------ escena 3D
        marco3d, interior3d = self._tarjeta(contenedor, "ESCENA 3D EN TIEMPO REAL", "VPython")
        marco3d.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        self.texto_3d = tk.Label(
            interior3d,
            text="",
            bg=PANEL,
            fg=TEXTO_SUAVE,
            font=(FUENTE, 8),
            justify="left",
            anchor="w",
            wraplength=640,
        )
        self.texto_3d.pack(fill="x", pady=(0, 6))

        fila = tk.Frame(interior3d, bg=PANEL)
        fila.pack(fill="x")
        self.btn_abrir_3d = ttk.Button(
            fila, text="Abrir escena 3D en el navegador", style="Acento.TButton",
            command=self.abrir_escena,
        )
        self.btn_abrir_3d.pack(side="left")
        ttk.Button(fila, text="Vista lateral", command=lambda: self._fijar_camara("lateral")).pack(side="left", padx=(6, 0))
        ttk.Button(fila, text="Vista aérea", command=lambda: self._fijar_camara("aerea")).pack(side="left", padx=6)
        ttk.Button(fila, text="Centrar", command=lambda: self._fijar_camara("general")).pack(side="left")

        # --------------------------------------------- gráficas en vivo
        marco_gr, interior_gr = self._tarjeta(contenedor, "GRÁFICAS EN TIEMPO REAL", "altura y posición")
        marco_gr.grid(row=1, column=0, sticky="nsew")

        contenedor_fig = tk.Frame(interior_gr, bg="white")
        contenedor_fig.pack(fill="both", expand=True)
        self.canvas_vivo = FigureCanvasTkAgg(self.grafica_viva.figura, master=contenedor_fig)
        self.canvas_vivo.draw()
        self.canvas_vivo.get_tk_widget().pack(fill="both", expand=True)

        pie = tk.Frame(interior_gr, bg=PANEL)
        pie.pack(fill="x", pady=(6, 0))
        self.etiqueta_avance = tk.Label(
            pie, text="t = 0.00 s", bg=PANEL, fg=TEXTO_SUAVE, font=(FUENTE_MONO, 9)
        )
        self.etiqueta_avance.pack(side="left")
        ttk.Button(pie, text="Ver las 6 gráficas", command=self.ver_graficas).pack(side="right")

    # ------------------------------ resultados ----------------------------
    def _crear_panel_resultados(self, padre: Any) -> None:
        contenedor = tk.Frame(padre, bg=FONDO)
        contenedor.grid(row=0, column=2, sticky="nsew")

        marco, interior = self._tarjeta(contenedor, "RESULTADOS EN TIEMPO REAL")
        marco.pack(fill="both", expand=True)

        # Indicador de estado
        caja_estado = tk.Frame(interior, bg=PANEL_ALT, highlightbackground=BORDE, highlightthickness=1)
        caja_estado.pack(fill="x", pady=(0, 8))
        tk.Label(caja_estado, text="ESTADO DEL CUERPO", bg=PANEL_ALT, fg=TEXTO_SUAVE,
                 font=(FUENTE, 7)).pack(anchor="w", padx=8, pady=(6, 0))
        self.etiqueta_estado = tk.Label(
            caja_estado,
            text=TEXTO_ESTADO[ESTADO_LISTO],
            bg=PANEL_ALT,
            fg=COLOR_ESTADO[ESTADO_LISTO],
            font=(FUENTE, 11, "bold"),
            anchor="w",
        )
        self.etiqueta_estado.pack(fill="x", padx=8, pady=(0, 6))

        # Filas clave / valor
        self.valores: dict[str, Any] = {}
        filas = [
            ("tiempo", "Tiempo transcurrido", "s"),
            ("x", "Posición horizontal x", "m"),
            ("y", "Altura actual y", "m"),
            ("vx", "Velocidad horizontal vx", "m/s"),
            ("vy", "Velocidad vertical vy", "m/s"),
            ("v", "Velocidad resultante |v|", "m/s"),
            ("ax", "Aceleración horizontal ax", "m/s²"),
            ("g", "Aceleración gravitatoria g", "m/s²"),
            ("fuerza", "Fuerza aplicada F", "N"),
            ("energia", "Energía cinética Ec", "J"),
        ]
        rejilla = tk.Frame(interior, bg=PANEL)
        rejilla.pack(fill="x")
        rejilla.columnconfigure(1, weight=1)
        for fila, (clave, etiqueta, unidad) in enumerate(filas):
            tk.Label(rejilla, text=etiqueta, bg=PANEL, fg=TEXTO_SUAVE, font=(FUENTE, 8),
                     anchor="w").grid(row=fila, column=0, sticky="w", pady=2)
            valor = tk.Label(rejilla, text="—", bg=PANEL, fg="#f8fafc",
                             font=(FUENTE_MONO, 10, "bold"), anchor="e")
            valor.grid(row=fila, column=1, sticky="e", padx=(4, 0), pady=2)
            tk.Label(rejilla, text=unidad, bg=PANEL, fg="#64748b", font=(FUENTE, 8),
                     width=5, anchor="w").grid(row=fila, column=2, sticky="w", pady=2)
            self.valores[clave] = valor

        # Separador
        tk.Frame(interior, bg=BORDE, height=1).pack(fill="x", pady=8)

        # Información del cálculo
        tk.Label(interior, text="CÁLCULO APLICADO", bg=PANEL, fg=ACENTO,
                 font=(FUENTE, 8, "bold")).pack(anchor="w")
        self.etiqueta_formula = tk.Label(
            interior,
            text="ax = a + F/m\n(segunda ley de Newton)",
            bg=PANEL,
            fg=TEXTO_SUAVE,
            font=(FUENTE_MONO, 8),
            justify="left",
            anchor="w",
            wraplength=300,
        )
        self.etiqueta_formula.pack(fill="x", pady=(2, 6))

        self.etiqueta_resumen_final = tk.Label(
            interior,
            text="",
            bg=PANEL,
            fg=EXITO,
            font=(FUENTE, 8),
            justify="left",
            anchor="w",
            wraplength=300,
        )
        self.etiqueta_resumen_final.pack(fill="x")

    # ------------------------------------------------------------------
    # Historial
    # ------------------------------------------------------------------
    def _cargar_historial(self) -> None:
        cargados = self.registro.cargar()
        self._refrescar_tabla()
        if self.registro.ultimo_error:
            self._mensaje(self.registro.ultimo_error)
        elif cargados:
            self._mensaje(f"Historial cargado: {cargados} experimento(s).")

    def _refrescar_tabla(self) -> None:
        for item in self.tabla.get_children():
            self.tabla.delete(item)
        for numero, fila in self.registro.filas_tabla():
            self.tabla.insert("", "end", iid=numero, values=fila)

    def _numeros_seleccionados(self) -> list[int]:
        return [int(iid) for iid in self.tabla.selection() if str(iid).isdigit()]

    def limpiar_historial(self) -> None:
        if self.registro.esta_vacio():
            self._mensaje("El historial ya está vacío.")
            return
        if not messagebox.askyesno(
            "Borrar historial",
            "¿Desea eliminar todos los experimentos guardados?\n"
            "Esta acción también borra el archivo datos/experimentos.json.",
            parent=self,
        ):
            return
        self.registro.limpiar()
        self._refrescar_tabla()
        self._mensaje("Historial de experimentos borrado.")

    def exportar_csv(self) -> None:
        if self.registro.esta_vacio():
            messagebox.showinfo("Sin datos", "Todavía no hay experimentos para exportar.", parent=self)
            return
        destino = filedialog.asksaveasfilename(
            parent=self,
            title="Exportar historial",
            defaultextension=".csv",
            initialfile="experimentos_fisica.csv",
            filetypes=[("Archivo CSV", "*.csv"), ("Todos los archivos", "*.*")],
        )
        if not destino:
            return
        try:
            ruta = self.registro.exportar_csv(destino)
            messagebox.showinfo("Historial exportado", f"Se guardó en:\n{ruta}", parent=self)
            self._mensaje(f"Historial exportado a {ruta}")
        except Exception as error:  # pragma: no cover
            messagebox.showerror("No se pudo exportar", str(error), parent=self)

    # ------------------------------------------------------------------
    # Presets
    # ------------------------------------------------------------------
    PRESETS: dict[str, dict[str, float]] = {
        "ejemplo_1": dict(masa=2.0, velocidad_inicial=3.0, aceleracion_configurada=0.0,
                          fuerza_aplicada=4.0, gravedad=9.81, tiempo_simulacion=5.0,
                          altura_inicial=10.0, velocidad_vertical_inicial=0.0, posicion_inicial_x=0.0),
        "ejemplo_2": dict(masa=10.0, velocidad_inicial=3.0, aceleracion_configurada=0.0,
                          fuerza_aplicada=4.0, gravedad=9.81, tiempo_simulacion=5.0,
                          altura_inicial=10.0, velocidad_vertical_inicial=0.0, posicion_inicial_x=0.0),
        "caida_libre": dict(masa=2.0, velocidad_inicial=0.0, aceleracion_configurada=0.0,
                            fuerza_aplicada=0.0, gravedad=9.81, tiempo_simulacion=5.0,
                            altura_inicial=20.0, velocidad_vertical_inicial=0.0, posicion_inicial_x=0.0),
        "lanzamiento": dict(masa=1.0, velocidad_inicial=12.0, aceleracion_configurada=0.0,
                            fuerza_aplicada=0.0, gravedad=9.81, tiempo_simulacion=5.0,
                            altura_inicial=15.0, velocidad_vertical_inicial=0.0, posicion_inicial_x=0.0),
    }

    def _aplicar_preset(self, clave: str) -> None:
        datos = self.PRESETS.get(clave)
        if not datos:
            return
        for nombre, valor in datos.items():
            if nombre in self.controles:
                self.controles[nombre].set(valor)
        self._mensaje(
            "Ejemplo cargado. Pulse INICIAR SIMULACIÓN; al terminar podrá comparar con el historial."
        )

    # ------------------------------------------------------------------
    # Lectura y validación de parámetros
    # ------------------------------------------------------------------
    def _leer_parametros(self) -> fis.ParametrosSimulacion:
        errores: list[dict[str, str]] = []
        valores: dict[str, float] = {}
        for clave, control in self.controles.items():
            try:
                valores[clave] = control.get()
            except ValueError as error:
                errores.append({
                    "campo": fis.ParametrosSimulacion.ETIQUETAS.get(clave, (clave, ""))[0],
                    "mensaje": str(error),
                })
        if errores:
            raise fis.ErrorValidacion(errores)
        parametros = fis.ParametrosSimulacion(**valores)
        parametros.validado()  # lanza ErrorValidacion con mensajes claros
        return parametros

    # ------------------------------------------------------------------
    # Control de la simulación
    # ------------------------------------------------------------------
    def iniciar_simulacion(self) -> None:
        try:
            parametros = self._leer_parametros()
            modelo = fis.ModeloMovimiento(parametros)
        except fis.ErrorValidacion as error:
            messagebox.showerror("Datos inválidos", error.texto, parent=self)
            self._mensaje("Revise los valores: hay parámetros inválidos.")
            return
        except Exception as error:  # pragma: no cover - protección adicional
            messagebox.showerror("Error inesperado", f"No se pudo iniciar la simulación:\n{error}", parent=self)
            return

        self._detener_bucle()
        self.modelo = modelo
        self.resultado = modelo.simular(muestras=1201)
        self.t_sim = 0.0
        self._frames = 0

        # Preparar escena 3D y gráficas
        try:
            self.escenario.preparar(modelo, self.resultado)
        except Exception as error:  # pragma: no cover - la escena no debe romper la app
            self._mensaje(f"Aviso de la escena 3D: {error}")
        self.grafica_viva.preparar(self.resultado)
        self.canvas_vivo.draw_idle()

        self.estado = ESTADO_EJECUTANDO
        self.etiqueta_resumen_final.configure(text="")
        self._actualizar_estado()
        self._refrescar_resultados(modelo.evaluar(0.0))
        self._actualizar_botones()

        p = parametros
        self._mensaje(
            f"Simulación iniciada · ax = {modelo.aceleracion_horizontal:.3f} m/s² · "
            f"duración {modelo.tiempo_final:.2f} s · "
            f"{'el cuerpo llega al suelo' if modelo.cae_al_suelo else 'no llega al suelo'}"
        )
        if math.isfinite(modelo.tiempo_caida):
            tiempo_caida_texto = f"t caída = {modelo.tiempo_caida:.3f} s"
        else:
            tiempo_caida_texto = "t caída: nunca llega al suelo"
        self.etiqueta_formula.configure(
            text=(
                f"ax = a + F/m = {p.aceleracion_configurada:g} + "
                f"{p.fuerza_aplicada:g}/{p.masa:g}\n"
                f"ax = {modelo.aceleracion_horizontal:.3f} m/s²\n"
                f"{tiempo_caida_texto}\n"
                f"F = m·a = {p.masa:g} · {modelo.aceleracion_horizontal:.3f} = "
                f"{modelo.fuerza_equivalente:.2f} N"
            )
        )

        if modelo.tiempo_final <= 1e-9:
            self._finalizar()
            return

        self._ultimo_tick = time.perf_counter()
        self._after_id = self.after(self._intervalo_ms, self._tick)

    # ------------------------------------------------------------------
    def _tick(self) -> None:
        """Un fotograma de la animación (no bloquea la interfaz)."""
        self._after_id = None
        if self.estado != ESTADO_EJECUTANDO or self.modelo is None:
            return

        ahora = time.perf_counter()
        delta = min(max(ahora - self._ultimo_tick, 0.0), 0.25)
        self._ultimo_tick = ahora
        try:
            factor = float(self.var_velocidad.get())
        except Exception:  # pragma: no cover
            factor = 1.0
        self.t_sim = min(self.t_sim + delta * max(factor, 0.05), self.modelo.tiempo_final)

        muestra = self.modelo.evaluar(self.t_sim)
        try:
            self.escenario.actualizar(muestra)
        except Exception as error:  # pragma: no cover
            self._mensaje(f"Aviso de la escena 3D: {error}")

        self._refrescar_resultados(muestra)
        self.grafica_viva.actualizar(self.t_sim)
        self.etiqueta_avance.configure(text=f"t = {muestra.tiempo:.2f} s")

        self._frames += 1
        if self._frames % 3 == 0:
            self.canvas_vivo.draw_idle()

        if self.modelo.tiempo_final - self.t_sim <= 1e-9:
            self._finalizar()
            return
        self._after_id = self.after(self._intervalo_ms, self._tick)

    # ------------------------------------------------------------------
    def _detener_bucle(self) -> None:
        if self._after_id is not None:
            try:
                self.after_cancel(self._after_id)
            except Exception:  # pragma: no cover
                pass
            self._after_id = None

    def pausar_simulacion(self) -> None:
        if self.estado != ESTADO_EJECUTANDO:
            self._mensaje("Sólo se puede pausar una simulación en movimiento.")
            return
        self._detener_bucle()
        self.estado = ESTADO_PAUSADO
        self._actualizar_estado()
        self._actualizar_botones()
        self._mensaje(f"Simulación pausada en t = {self.t_sim:.2f} s.")

    def reanudar_simulacion(self) -> None:
        if self.estado != ESTADO_PAUSADO or self.modelo is None:
            self._mensaje("Sólo se puede reanudar una simulación pausada.")
            return
        self.estado = ESTADO_EJECUTANDO
        self._ultimo_tick = time.perf_counter()
        self._actualizar_estado()
        self._actualizar_botones()
        self._after_id = self.after(self._intervalo_ms, self._tick)
        self._mensaje("Simulación reanudada.")

    def alternar_pausa(self) -> None:
        if self.estado == ESTADO_EJECUTANDO:
            self.pausar_simulacion()
        elif self.estado == ESTADO_PAUSADO:
            self.reanudar_simulacion()

    def reiniciar_simulacion(self) -> None:
        self._detener_bucle()
        self.t_sim = 0.0
        self._frames = 0
        if self.modelo is None:
            self.estado = ESTADO_LISTO
            self._actualizar_estado()
            self._actualizar_botones()
            self._mensaje("Configure las variables y pulse INICIAR SIMULACIÓN.")
            return

        try:
            self.escenario.preparar(self.modelo, self.resultado)
        except Exception as error:  # pragma: no cover
            self._mensaje(f"Aviso de la escena 3D: {error}")

        if self.resultado is not None:
            self.grafica_viva.preparar(self.resultado)
            self.canvas_vivo.draw_idle()

        self.estado = ESTADO_LISTO
        self._actualizar_estado()
        self._refrescar_resultados(self.modelo.evaluar(0.0))
        self.etiqueta_avance.configure(text="t = 0.00 s")
        self.etiqueta_resumen_final.configure(text="")
        self._actualizar_botones()
        self._mensaje("Simulación reiniciada: el cuerpo volvió a su posición inicial.")

    def limpiar_trayectoria(self) -> None:
        try:
            self.escenario.limpiar_trayectoria()
        except Exception as error:  # pragma: no cover
            self._mensaje(f"No se pudo limpiar la trayectoria 3D: {error}")
            return
        if self.resultado is not None:
            self.grafica_viva.preparar(self.resultado)
            self.canvas_vivo.draw_idle()
        if self.escenario.disponible:
            self._mensaje("Trayectoria borrada. El cuerpo continúa en su posición actual.")
        else:
            self._mensaje("Trayectoria de la escena 3D borrada (modo sin 3D activo).")

    # ------------------------------------------------------------------
    def _finalizar(self) -> None:
        self._detener_bucle()
        if self.modelo is not None:
            muestra = self.modelo.evaluar(self.modelo.tiempo_final)
            self.t_sim = muestra.tiempo
            self._refrescar_resultados(muestra)
            self.grafica_viva.actualizar(muestra.tiempo)
            self.canvas_vivo.draw_idle()
            try:
                self.escenario.actualizar(muestra)
            except Exception:  # pragma: no cover
                pass

        self.estado = ESTADO_FINALIZADO
        self._actualizar_estado()
        self._actualizar_botones()

        if self.resultado is not None:
            r = self.resultado
            texto = (
                f"t caída: {r.tiempo_caida:.3f} s · x final: {r.x[-1]:.2f} m\n"
                f"v final: {r.velocidad_final:.2f} m/s · Ec final: {r.energia_cinetica_final:.2f} J\n"
                f"v impacto: {r.velocidad_impacto:.2f} m/s"
            )
            self.etiqueta_resumen_final.configure(text=texto)
            self._mensaje(
                f"Simulación terminada en t = {r.tiempo_total:.2f} s · "
                f"desplazamiento = {r.desplazamiento_horizontal:.2f} m"
            )

            if self.var_guardar.get():
                self._guardar_experimento()

        self.etiqueta_avance.configure(text=f"t = {self.t_sim:.2f} s  (fin)")

    def _guardar_experimento(self) -> None:
        if self.resultado is None:
            return
        experimento = self.registro.agregar(self.resultado.parametros, self.resultado)
        self._refrescar_tabla()
        self.tabla.selection_set(str(experimento.numero))
        self.tabla.see(str(experimento.numero))
        if self.registro.ultimo_error:
            self._mensaje(self.registro.ultimo_error)
        else:
            self._mensaje(
                f"Experimento {experimento.numero} guardado en el historial. "
                "Use 'Comparar seleccionados' para contrastarlo."
            )

    # ------------------------------------------------------------------
    # Refresco de paneles
    # ------------------------------------------------------------------
    def _refrescar_resultados(self, muestra: fis.MuestraInstante) -> None:
        self.valores["tiempo"].configure(text=f"{muestra.tiempo:7.2f}")
        self.valores["x"].configure(text=f"{muestra.x:7.2f}")
        self.valores["y"].configure(text=f"{muestra.y:7.2f}")
        self.valores["vx"].configure(text=f"{muestra.vx:7.2f}")
        self.valores["vy"].configure(text=f"{muestra.vy:7.2f}")
        self.valores["v"].configure(text=f"{muestra.velocidad:7.2f}")
        self.valores["ax"].configure(text=f"{muestra.aceleracion_horizontal:7.2f}")
        self.valores["g"].configure(text=f"{-muestra.aceleracion_vertical:7.2f}")
        self.valores["fuerza"].configure(text=f"{muestra.fuerza_aplicada:7.2f}")
        self.valores["energia"].configure(text=f"{muestra.energia_cinetica:7.2f}")

    def _refrescar_resultados_iniciales(self) -> None:
        for etiqueta in self.valores.values():
            etiqueta.configure(text="—")
        self.etiqueta_estado.configure(
            text=TEXTO_ESTADO[ESTADO_LISTO], fg=COLOR_ESTADO[ESTADO_LISTO]
        )
        self.etiqueta_avance.configure(text="t = 0.00 s")

    def _actualizar_estado(self) -> None:
        self.etiqueta_estado.configure(
            text=TEXTO_ESTADO.get(self.estado, self.estado),
            fg=COLOR_ESTADO.get(self.estado, TEXTO_SUAVE),
        )

    def _actualizar_botones(self) -> None:
        ejecutando = self.estado == ESTADO_EJECUTANDO
        pausado = self.estado == ESTADO_PAUSADO
        self.btn_iniciar.configure(state="disabled" if ejecutando else "normal")
        self.btn_pausar.configure(state="normal" if ejecutando else "disabled")
        self.btn_reanudar.configure(state="normal" if pausado else "disabled")
        self.btn_reiniciar.configure(state="disabled" if ejecutando else "normal")
        self.btn_limpiar.configure(state="disabled" if ejecutando else "normal")

    # ------------------------------------------------------------------
    # Escena 3D
    # ------------------------------------------------------------------
    @property
    def escenario(self) -> "escena3d.Escenario3DBase":
        """Escena 3D disponible en este momento (real o de reserva)."""
        return self.cargador_3d.escenario

    def _revisar_escena_3d(self) -> None:
        """Comprueba si la escena terminó de cargar y la incorpora."""
        cargador = self.cargador_3d
        if cargador.listo and not self._escena_incorporada:
            self._escena_incorporada = True
            self._mostrar_estado_3d()
            self._mensaje("Escena 3D lista. Ya puede iniciar la simulación.")
            # Si el usuario ya había iniciado, se coloca el cuerpo donde va.
            if self.modelo is not None and self.resultado is not None:
                try:
                    self.escenario.preparar(self.modelo, self.resultado)
                    self.escenario.actualizar(self.modelo.evaluar(self.t_sim))
                except Exception as error:  # pragma: no cover
                    self._mensaje(f"Aviso de la escena 3D: {error}")
        elif cargador.fallido and not self._escena_incorporada:
            self._escena_incorporada = True
            self._mostrar_estado_3d()
        elif (not self._escena_incorporada
              and cargador.segundos_esperando() > CargadorEscena3D.TIEMPO_MAXIMO):
            self._mensaje(
                "La escena 3D todavía no se conecta. Abra (o recargue) la pestaña "
                "del navegador; el simulador sigue funcionando sin ella."
            )
            self.texto_3d.configure(
                text=(
                    "Se está esperando la conexión con la pestaña del navegador.\n"
                    "Si no aparece, revise que el navegador no esté bloqueando "
                    "la dirección http://localhost. Mientras tanto, los cálculos "
                    "y las gráficas funcionan normalmente."
                ),
                fg=ALERTA,
            )
        if not self._escena_incorporada or cargador.estado == "iniciando":
            self.after(400, self._revisar_escena_3d)

    def _mostrar_estado_3d(self) -> None:
        if self.cargador_3d.estado == "iniciando":
            self.etiqueta_3d.configure(text="Escena 3D: iniciando…", fg=ALERTA, bg="#2a2410")
            self.texto_3d.configure(
                text="Abriendo la escena 3D en el navegador. Esto puede tardar unos segundos…",
                fg=TEXTO_SUAVE,
            )
            self.btn_abrir_3d.configure(state="disabled")
            self.etiqueta_url.configure(text="")
            return

        if self.escenario.disponible:
            url = self.escenario.url
            self.etiqueta_3d.configure(text="Escena 3D: activa", fg=EXITO, bg="#0f2a24")
            self.texto_3d.configure(
                text=(
                    "La escena 3D se muestra en su navegador. Si no se abrió "
                    "automáticamente, pulse «Abrir escena 3D en el navegador».\n"
                    "Puede girar con el ratón, hacer zoom con la rueda y elegir "
                    "la vista desde el panel de la izquierda."
                ),
                fg=TEXTO_SUAVE,
            )
            self.etiqueta_url.configure(text=url or "")
            self.btn_abrir_3d.configure(state="normal")
        else:
            self.etiqueta_3d.configure(text="Escena 3D: no disponible", fg=ALERTA, bg="#2a2410")
            self.texto_3d.configure(
                text=(
                    "No se pudo iniciar VPython, pero el simulador sigue siendo "
                    "funcional: se calculan los resultados y las gráficas.\n"
                    f"Detalle: {self.escenario.mensaje}"
                ),
                fg=ALERTA,
            )
            self.etiqueta_url.configure(text="3D no disponible")
            self.btn_abrir_3d.configure(state="disabled")

    def abrir_escena(self) -> None:
        url = self.escenario.url
        if not url:
            messagebox.showinfo(
                "Escena 3D",
                "No se pudo determinar la dirección de la escena.\n"
                "En VPython la escena se abre automáticamente en el navegador "
                "cuando el programa inicia.",
                parent=self,
            )
            return
        try:
            webbrowser.open(url)
            self._mensaje(f"Escena 3D abierta en el navegador: {url}")
        except Exception as error:  # pragma: no cover
            messagebox.showerror("No se pudo abrir el navegador", str(error), parent=self)

    def _al_cambiar_camara(self, _evento: Any = None) -> None:
        etiqueta = self.var_camara.get()
        for modo, texto in escena3d.MODOS_CAMARA.items():
            if texto == etiqueta:
                self._fijar_camara(modo)
                return

    def _fijar_camara(self, modo: str) -> None:
        try:
            self.escenario.configurar_camara(modo)
            self.var_camara.set(escena3d.MODOS_CAMARA.get(modo, ""))
            self._mensaje(f"Cámara: {escena3d.MODOS_CAMARA.get(modo, modo)}")
        except Exception as error:  # pragma: no cover
            self._mensaje(f"No se pudo cambiar la cámara: {error}")

    # ------------------------------------------------------------------
    # Ventanas de gráficas y comparación
    # ------------------------------------------------------------------
    def ver_graficas(self) -> None:
        """Abre la ventana con las seis gráficas del experimento."""
        resultado = self.resultado
        etiqueta = "Simulación actual"

        # Si el usuario seleccionó exactamente un experimento del historial se
        # muestran sus gráficas; si no, las de la simulación en pantalla.
        seleccion = self._numeros_seleccionados()
        if len(seleccion) == 1:
            experimento = self.registro.obtener(seleccion[0])
            if experimento is not None:
                resultado = registro_mod.resultado_de(experimento)
                etiqueta = f"Exp. {experimento.numero}"

        if resultado is None:
            messagebox.showinfo(
                "Sin datos",
                "Primero ejecute una simulación o seleccione un experimento "
                "del historial.",
                parent=self,
            )
            return

        try:
            VentanaGraficas(self, resultado, etiqueta)
            self._mensaje(f"Gráficas abiertas: {etiqueta}.")
        except Exception as error:  # pragma: no cover
            messagebox.showerror("No se pudieron crear las gráficas", str(error), parent=self)

    def comparar_seleccionados(self) -> None:
        numeros = self._numeros_seleccionados()
        if len(numeros) < 2:
            messagebox.showinfo(
                "Comparación de experimentos",
                "Seleccione al menos dos experimentos en el historial "
                "(mantenga pulsada la tecla Ctrl y haga clic).\n\n"
                "Si aún no tiene dos experimentos, ejecute la simulación dos veces "
                "cambiando, por ejemplo, la masa.",
                parent=self,
            )
            return
        seleccionados = self.registro.por_numeros(numeros)
        self._abrir_comparacion(seleccionados)

    def comparar_todos(self) -> None:
        if len(self.registro) < 2:
            messagebox.showinfo(
                "Comparación de experimentos",
                "Necesita al menos dos experimentos guardados.\n"
                "Ejecute la simulación dos veces con parámetros distintos.",
                parent=self,
            )
            return
        self._abrir_comparacion(self.registro.experimentos)

    def _abrir_comparacion(self, seleccionados: list[Any]) -> None:
        try:
            VentanaComparacion(self, seleccionados)
            self._mensaje(f"Comparando {len(seleccionados)} experimentos.")
        except Exception as error:  # pragma: no cover
            messagebox.showerror("No se pudo comparar", str(error), parent=self)

    # ------------------------------------------------------------------
    # Ayuda
    # ------------------------------------------------------------------
    def mostrar_ayuda(self) -> None:
        texto = (
            "CÓMO USAR EL SIMULADOR\n\n"
            "1. Ajuste las siete variables físicas en el panel izquierdo "
            "(masa, velocidad inicial, aceleración configurada, fuerza aplicada, "
            "gravedad, tiempo y altura inicial).\n\n"
            "2. Pulse INICIAR SIMULACIÓN (F5). La esfera se mueve en la escena 3D "
            "y los valores del panel derecho se actualizan en tiempo real.\n\n"
            "3. Use PAUSAR (espacio) para detener la animación y REANUDAR para "
            "continuar. REINICIAR devuelve el cuerpo a la posición inicial.\n\n"
            "4. Al terminar, el experimento se guarda en el historial inferior. "
            "Cambie una variable, simule otra vez y seleccione dos filas con "
            "Ctrl + clic para comparar las curvas y la tabla.\n\n"
            "5. Con 'Ver las 6 gráficas' se abren las gráficas de posición, "
            "velocidad, aceleración y energía. Se pueden guardar como PNG.\n\n"
            "Fórmulas: ax = a + F/m,  x = x₀ + v₀t + ½axt²,  "
            "y = h₀ + vy₀t − ½gt²,  vx = v₀ + axt,  vy = vy₀ − gt,  "
            "v = √(vx²+vy²),  Ec = ½mv²."
        )
        self._ventana_texto("Cómo usar el simulador", texto)

    def mostrar_acerca(self) -> None:
        texto = (
            "SIMULADOR 3D DE MOVIMIENTO Y CAÍDA LIBRE\n\n"
            "Proyecto académico del SENA · Análisis y Desarrollo de Software (ADSO)\n\n"
            "Tecnologías: Python · VPython · Matplotlib · NumPy · Tkinter\n\n"
            "El programa calcula la posición y la velocidad de un cuerpo con "
            "las ecuaciones del movimiento uniformemente acelerado y la caída "
            "libre, las representa en 3D y permite comparar experimentos."
        )
        self._ventana_texto("Acerca de", texto)

    def _ventana_texto(self, titulo: str, texto: str) -> None:
        ventana = tk.Toplevel(self)
        ventana.title(titulo)
        ventana.configure(bg=FONDO)
        ventana.geometry("720x560")
        ventana.transient(self)
        caja = tk.Text(
            ventana,
            wrap="word",
            bg=PANEL,
            fg=TEXTO,
            font=(FUENTE, 10),
            padx=16,
            pady=16,
            relief="flat",
            highlightthickness=0,
        )
        caja.insert("1.0", texto)
        caja.configure(state="disabled")
        caja.pack(fill="both", expand=True, padx=12, pady=12)
        ttk.Button(ventana, text="Cerrar", command=ventana.destroy).pack(pady=(0, 12))

    # ------------------------------------------------------------------
    # Utilidades
    # ------------------------------------------------------------------
    def _mensaje(self, texto: str) -> None:
        self.etiqueta_mensaje.configure(text=f"  {texto}")

    def _al_cerrar(self) -> None:
        if self.estado == ESTADO_EJECUTANDO:
            if not messagebox.askyesno(
                "Salir",
                "La simulación está en curso. ¿Desea cerrar el simulador?",
                parent=self,
            ):
                return
        self.cerrar_aplicacion()
        self.destroy()

    def cerrar_aplicacion(self) -> None:
        """Detiene la animación, guarda el historial y cierra la escena 3D."""
        self._detener_bucle()
        try:
            self.registro.guardar()
        except Exception:  # pragma: no cover
            pass
        try:
            self.escenario.cerrar()
        except Exception:  # pragma: no cover
            pass


# ---------------------------------------------------------------------------
# Fábrica de la aplicación
# ---------------------------------------------------------------------------
def crear_aplicacion(preferir_3d: bool = True) -> "AplicacionSimulador":
    """Crea la ventana principal (lanza un error claro si falta Tkinter)."""
    if not TKINTER_DISPONIBLE:
        raise RuntimeError(
            "Tkinter no está disponible en este equipo.\n"
            "En Windows viene incluido con Python (python.org). "
            "En Linux instale el paquete python3-tk."
        )
    return AplicacionSimulador(preferir_3d=preferir_3d)
