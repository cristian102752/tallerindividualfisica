"""
graficas.py
=========================================================================
Construcción de todas las gráficas del simulador con Matplotlib.

Responsabilidades:
    * Gráficas completas de una simulación (x, y, vx, vy, a, Ec vs tiempo).
    * Gráficas de comparación de varios experimentos.
    * Gráficas en tiempo real (clase ``GraficaTiempoReal``), que la interfaz
      incrusta dentro de una ventana Tkinter y actualiza fotograma a fotograma.

Este módulo NO importa Tkinter: sólo crea objetos ``Figure`` de Matplotlib.
Así puede probarse sin pantalla (backend Agg) y reutilizarse en informes.
=========================================================================
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Sequence

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.figure import Figure

from fisica import ResultadoSimulacion

__all__ = [
    "COLORES",
    "PALETA",
    "aplicar_estilo",
    "crear_figura_simulacion",
    "crear_figura_comparacion",
    "crear_figura_resumen",
    "GraficaTiempoReal",
    "guardar_figura",
]

# ---------------------------------------------------------------------------
# Identidad visual
# ---------------------------------------------------------------------------
COLORES = {
    "x": "#0ea5e9",      # posición horizontal  -> azul
    "y": "#16a34a",      # altura               -> verde
    "vx": "#f59e0b",     # velocidad horizontal -> ámbar
    "vy": "#ef4444",     # velocidad vertical   -> rojo
    "a": "#8b5cf6",      # aceleración          -> violeta
    "e": "#0891b2",      # energía cinética     -> cian oscuro
    "guia": "#cbd5e1",
    "texto": "#0f172a",
    "cuadricula": "#e2e8f0",
}

PALETA = [
    "#0ea5e9", "#f97316", "#22c55e", "#a855f7",
    "#ef4444", "#14b8a6", "#eab308", "#64748b",
]


def aplicar_estilo() -> None:
    """Aplica un estilo limpio y legible (apto para imprimir en el informe)."""
    matplotlib.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#94a3b8",
        "axes.labelcolor": COLORES["texto"],
        "axes.titlecolor": COLORES["texto"],
        "axes.titlesize": 10,
        "axes.titleweight": "bold",
        "axes.labelsize": 9,
        "axes.grid": True,
        "axes.grid.axis": "both",
        "grid.color": COLORES["cuadricula"],
        "grid.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.color": "#334155",
        "ytick.color": "#334155",
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "legend.fontsize": 8,
        "legend.framealpha": 0.9,
        "font.size": 9,
        "lines.linewidth": 2.0,
        "figure.dpi": 100,
    })


aplicar_estilo()


# ---------------------------------------------------------------------------
# Utilidades internas
# ---------------------------------------------------------------------------
def _marcar_aterrizaje(eje, resultado: ResultadoSimulacion) -> None:
    """Dibuja una línea vertical punteada en el instante de contacto con el suelo."""
    if math.isfinite(resultado.tiempo_caida) and resultado.tiempo_caida <= resultado.tiempo_total + 1e-9:
        eje.axvline(
            resultado.tiempo_caida,
            color="#ef4444",
            linestyle=":",
            linewidth=1.2,
            alpha=0.8,
            label=f"Contacto con el suelo: {resultado.tiempo_caida:.2f} s",
        )


def _formato_numero(valor: float, decimales: int = 2) -> str:
    if not math.isfinite(valor):
        return "∞"
    return f"{valor:.{decimales}f}"


# ---------------------------------------------------------------------------
# 1. Gráficas completas de una simulación
# ---------------------------------------------------------------------------
def crear_figura_simulacion(
    resultado: ResultadoSimulacion,
    titulo: str | None = None,
) -> Figure:
    """
    Figura con las cinco gráficas exigidas (más la energía cinética).

    Paneles:
        1. x(t)   posición horizontal  [m]
        2. y(t)   altura               [m]
        3. vx(t)  velocidad horizontal [m/s]
        4. vy(t)  velocidad vertical   [m/s]
        5. a(t)   aceleración          [m/s²]
        6. Ec(t)  energía cinética     [J]
    """
    p = resultado.parametros
    if titulo is None:
        titulo = (
            f"Simulación · m={p.masa:g} kg · v₀={p.velocidad_inicial:g} m/s · "
            f"F={p.fuerza_aplicada:g} N · g={p.gravedad:g} m/s² · h₀={p.altura_inicial:g} m"
        )

    figura, ejes = plt.subplots(3, 2, figsize=(11.6, 8.4), constrained_layout=True)
    figura.suptitle(titulo, fontsize=11, fontweight="bold", color=COLORES["texto"])

    t = resultado.tiempos

    paneles = [
        (ejes[0, 0], t, resultado.x, "Posición horizontal x(t)", "Posición x", "m", COLORES["x"], "Posición horizontal"),
        (ejes[0, 1], t, resultado.y, "Altura y(t)", "Altura y", "m", COLORES["y"], "Altura"),
        (ejes[1, 0], t, resultado.vx, "Velocidad horizontal vx(t)", "Velocidad vx", "m/s", COLORES["vx"], "Velocidad horizontal"),
        (ejes[1, 1], t, resultado.vy, "Velocidad vertical vy(t)", "Velocidad vy", "m/s", COLORES["vy"], "Velocidad vertical"),
        (ejes[2, 0], t, np.full_like(t, resultado.aceleracion_horizontal, dtype=float),
         "Aceleración horizontal a(t)", "Aceleración ax", "m/s²", COLORES["a"], "Aceleración horizontal (constante)"),
        (ejes[2, 1], t, resultado.energia_cinetica, "Energía cinética Ec(t)", "Energía Ec", "J", COLORES["e"], "Energía cinética"),
    ]

    for eje, xs, ys, titulo_panel, etiqueta_y, unidad, color, leyenda in paneles:
        eje.plot(xs, ys, color=color, label=leyenda)
        eje.set_title(titulo_panel)
        eje.set_xlabel("Tiempo t (s)")
        eje.set_ylabel(f"{etiqueta_y} ({unidad})")
        if np.any(ys):
            eje.axhline(0.0, color="#94a3b8", linewidth=0.8, alpha=0.6)
        _marcar_aterrizaje(eje, resultado)
        eje.legend(loc="best")
        eje.margins(x=0.01)

    # Información resumida al pie de la figura
    pie = (
        f"ax = {resultado.aceleracion_horizontal:.3f} m/s²  ·  "
        f"t caída = {_formato_numero(resultado.tiempo_caida)} s  ·  "
        f"desplazamiento = {resultado.desplazamiento_horizontal:.2f} m  ·  "
        f"v final = {resultado.velocidad_final:.2f} m/s  ·  "
        f"v impacto = {resultado.velocidad_impacto:.2f} m/s"
    )
    figura.text(0.5, -0.01, pie, ha="center", va="top", fontsize=8, color="#475569")
    return figura


# ---------------------------------------------------------------------------
# 2. Comparación de experimentos (curvas superpuestas)
# ---------------------------------------------------------------------------
def crear_figura_comparacion(
    resultados: Sequence[ResultadoSimulacion],
    etiquetas: Sequence[str] | None = None,
    titulo: str = "Comparación de experimentos",
) -> Figure:
    """Superpone hasta seis gráficas de varios experimentos para compararlos."""
    if not resultados:
        raise ValueError("Se necesita al menos un experimento para comparar.")

    if etiquetas is None:
        etiquetas = [f"Exp. {i + 1}" for i in range(len(resultados))]

    figura, ejes = plt.subplots(2, 2, figsize=(11.2, 7.4), constrained_layout=True)
    figura.suptitle(titulo, fontsize=11, fontweight="bold", color=COLORES["texto"])

    paneles = [
        (ejes[0, 0], "x", "Posición horizontal x(t)", "Posición x (m)"),
        (ejes[0, 1], "y", "Altura y(t)", "Altura y (m)"),
        (ejes[1, 0], "vx", "Velocidad horizontal vx(t)", "Velocidad vx (m/s)"),
        (ejes[1, 1], "velocidad", "Velocidad resultante |v|(t)", "Velocidad |v| (m/s)"),
    ]

    for indice, (resultado, etiqueta) in enumerate(zip(resultados, etiquetas)):
        color = PALETA[indice % len(PALETA)]
        for eje, atributo, _, _ in paneles:
            eje.plot(resultado.tiempos, getattr(resultado, atributo), color=color, label=etiqueta)

    for eje, _, titulo_panel, etiqueta_y in paneles:
        eje.set_title(titulo_panel)
        eje.set_xlabel("Tiempo t (s)")
        eje.set_ylabel(etiqueta_y)
        eje.legend(loc="best")
        eje.margins(x=0.01)

    return figura


# ---------------------------------------------------------------------------
# 3. Resumen comparativo en barras
# ---------------------------------------------------------------------------
def crear_figura_resumen(
    resultados: Sequence[ResultadoSimulacion],
    etiquetas: Sequence[str] | None = None,
) -> Figure:
    """Barras comparativas: tiempo de caída, desplazamiento y velocidad final."""
    if not resultados:
        raise ValueError("Se necesita al menos un experimento para comparar.")
    if etiquetas is None:
        etiquetas = [f"Exp. {i + 1}" for i in range(len(resultados))]

    figura, ejes = plt.subplots(1, 3, figsize=(11.2, 3.6), constrained_layout=True)
    figura.suptitle("Resumen comparativo de experimentos", fontsize=11, fontweight="bold")

    def _tiempo_caida_para_grafica(r: ResultadoSimulacion) -> float:
        # Si el cuerpo nunca llega al suelo se usa el tiempo simulado.
        if math.isfinite(r.tiempo_caida) and r.tiempo_caida <= 3600:
            return r.tiempo_caida
        return r.tiempo_total

    series = [
        ("Tiempo de caída (s)", [_tiempo_caida_para_grafica(r) for r in resultados], "#0ea5e9", "Segundos"),
        ("Desplazamiento horizontal (m)", [r.desplazamiento_horizontal for r in resultados], "#22c55e", "Metros"),
        ("Velocidad final (m/s)", [r.velocidad_final for r in resultados], "#f97316", "m/s"),
    ]

    for eje, (titulo, valores, color, etiqueta_y) in zip(ejes, series):
        x = np.arange(len(valores))
        barras = eje.bar(x, valores, color=color, alpha=0.85, edgecolor="white")
        eje.set_xticks(x, etiquetas, rotation=20, ha="right")
        eje.set_title(titulo)
        eje.set_ylabel(etiqueta_y)
        for barra, valor in zip(barras, valores):
            eje.annotate(
                f"{valor:.2f}",
                xy=(barra.get_x() + barra.get_width() / 2, barra.get_height()),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                fontsize=8,
                color="#334155",
            )

    return figura


# ---------------------------------------------------------------------------
# 4. Gráfica en tiempo real (para incrustar en Tkinter)
# ---------------------------------------------------------------------------
class GraficaTiempoReal:
    """
    Gráfica de dos paneles (altura y posición) que se actualiza mientras la
    simulación avanza.

    Se mantiene separada de Tkinter: la interfaz sólo inserta ``self.figura``
    en un ``FigureCanvasTkAgg`` y llama a ``actualizar(t)``.
    """

    def __init__(self) -> None:
        self.figura = Figure(figsize=(6.6, 4.6), dpi=100)
        self.figura.set_facecolor("white")
        self.eje_y = self.figura.add_subplot(2, 1, 1)
        self.eje_x = self.figura.add_subplot(2, 1, 2)
        self.figura.subplots_adjust(left=0.11, right=0.97, top=0.93, bottom=0.12, hspace=0.48)
        self._resultado: ResultadoSimulacion | None = None
        self._construir()

    # ------------------------------------------------------------------
    def _construir(self) -> None:
        self.eje_y.set_title("Altura y(t)  [m]")
        self.eje_x.set_title("Posición horizontal x(t)  [m]")
        for eje in (self.eje_y, self.eje_x):
            eje.set_xlabel("Tiempo t (s)")
            eje.grid(True, color=COLORES["cuadricula"], linewidth=0.8)
            eje.set_ylabel("Valor")
        self.eje_y.set_ylabel("Altura y (m)")
        self.eje_x.set_ylabel("Posición x (m)")
        self.eje_y.set_xlim(0, 1)
        self.eje_y.set_ylim(0, 1)
        self.eje_x.set_xlim(0, 1)
        self.eje_x.set_ylim(0, 1)
        self.eje_y.set_axisbelow(True)
        self.eje_x.set_axisbelow(True)

        # Curvas guía (trayectoria completa) y curvas "vivas" (punto actual)
        self._guia_y, = self.eje_y.plot([], [], color="#bbf7d0", linewidth=1.4, zorder=1)
        self._guia_x, = self.eje_x.plot([], [], color="#bae6fd", linewidth=1.4, zorder=1)
        self._linea_y, = self.eje_y.plot([], [], color=COLORES["y"], linewidth=2.2, zorder=2)
        self._linea_x, = self.eje_x.plot([], [], color=COLORES["x"], linewidth=2.2, zorder=2)
        self._punto_y, = self.eje_y.plot([], [], "o", color="#14532d", markersize=6, zorder=3)
        self._punto_x, = self.eje_x.plot([], [], "o", color="#0c4a6e", markersize=6, zorder=3)
        self._tiempo_y = self.eje_y.axvline(0, color="#94a3b8", linestyle=":", linewidth=1, zorder=0)
        self._tiempo_x = self.eje_x.axvline(0, color="#94a3b8", linestyle=":", linewidth=1, zorder=0)

        self.txt_y = self.eje_y.text(
            0.985, 0.92, "y = --", transform=self.eje_y.transAxes,
            ha="right", va="top", fontsize=8, color="#14532d",
            bbox={"boxstyle": "round,pad=0.25", "facecolor": "#f0fdf4", "edgecolor": "#bbf7d0"},
        )
        self.txt_x = self.eje_x.text(
            0.985, 0.92, "x = --", transform=self.eje_x.transAxes,
            ha="right", va="top", fontsize=8, color="#0c4a6e",
            bbox={"boxstyle": "round,pad=0.25", "facecolor": "#f0f9ff", "edgecolor": "#bae6fd"},
        )

    # ------------------------------------------------------------------
    def preparar(self, resultado: ResultadoSimulacion) -> None:
        """Fija las escalas y dibuja la trayectoria completa como guía."""
        self._resultado = resultado
        t = resultado.tiempos
        margen_t = max(0.05, (t[-1] - t[0]) * 0.05) if t.size else 0.05
        self.eje_y.set_xlim(0, max(t[-1], 0.1) + margen_t)
        self.eje_x.set_xlim(0, max(t[-1], 0.1) + margen_t)

        max_y = float(np.max(resultado.y)) if resultado.y.size else 1.0
        self.eje_y.set_ylim(0, max(max_y * 1.12, 0.5))

        min_x, max_x = float(np.min(resultado.x)), float(np.max(resultado.x))
        rango_x = max(max_x - min_x, 0.5)
        self.eje_x.set_ylim(min_x - rango_x * 0.08, max_x + rango_x * 0.12)

        self._guia_y.set_data(t, resultado.y)
        self._guia_x.set_data(t, resultado.x)
        self.actualizar(0.0)

    def limpiar(self) -> None:
        """Borra todo: se usa al reiniciar o al empezar un experimento nuevo."""
        self._resultado = None
        for artista in (self._guia_y, self._guia_x, self._linea_y, self._linea_x, self._punto_y, self._punto_x):
            artista.set_data([], [])
        self._tiempo_y.set_xdata([0, 0])
        self._tiempo_x.set_xdata([0, 0])
        for eje in (self.eje_y, self.eje_x):
            eje.set_xlim(0, 1)
            eje.set_ylim(0, 1)
        self.txt_y.set_text("y = --")
        self.txt_x.set_text("x = --")

    def actualizar(self, tiempo: float) -> None:
        """Marca el instante ``tiempo`` en las dos gráficas."""
        if self._resultado is None:
            return
        r = self._resultado
        i = r.indice_mas_cercano(tiempo)
        t = r.tiempos[: i + 1]

        self._linea_y.set_data(t, r.y[: i + 1])
        self._linea_x.set_data(t, r.x[: i + 1])
        self._punto_y.set_data([r.tiempos[i]], [r.y[i]])
        self._punto_x.set_data([r.tiempos[i]], [r.x[i]])
        self._tiempo_y.set_xdata([r.tiempos[i], r.tiempos[i]])
        self._tiempo_x.set_xdata([r.tiempos[i], r.tiempos[i]])
        self.txt_y.set_text(f"y = {r.y[i]:.2f} m  ·  t = {r.tiempos[i]:.2f} s")
        self.txt_x.set_text(f"x = {r.x[i]:.2f} m  ·  vx = {r.vx[i]:.2f} m/s")


# ---------------------------------------------------------------------------
# Guardado en disco
# ---------------------------------------------------------------------------
def guardar_figura(figura: Figure, ruta: str | Path, dpi: int = 150) -> Path:
    """Guarda una figura en PNG (creando las carpetas necesarias)."""
    destino = Path(ruta)
    destino.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(destino, dpi=dpi, bbox_inches="tight", facecolor=figura.get_facecolor())
    return destino
