"""
fisica.py
=========================================================================
Motor de cálculo físico del SIMULADOR 3D DE MOVIMIENTO Y CAÍDA LIBRE.

Este módulo NO sabe nada de gráficos, ventanas ni animación: sólo contiene
las ecuaciones del movimiento y las validaciones de los datos de entrada.
Separar el cálculo de la interfaz permite probar la física con pruebas
automáticas y reutilizarla en cualquier otro programa.

Modelo implementado (movimiento en 2 dimensiones, plano X-Y):

    Horizontal (MRUA, sin rozamiento)
        ax(t) = aceleracion_configurada + fuerza_aplicada / masa   (F = m·a)
        x(t)  = x0 + v0·t + ½·ax·t²
        vx(t) = v0 + ax·t

    Vertical (caída libre)
        y(t)  = h0 + vy0·t - ½·g·t²
        vy(t) = vy0 - g·t

    Resultantes
        v  = √(vx² + vy²)
        Ec = ½·m·v²

El cuerpo nunca atraviesa el suelo: cuando y(t) llega a 0 el movimiento
vertical se detiene (vy = 0) y el cuerpo queda apoyado, mientras el
movimiento horizontal continúa hasta el final del tiempo simulado.
=========================================================================
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Any, ClassVar

import numpy as np

__all__ = [
    "ParametrosSimulacion",
    "ModeloMovimiento",
    "MuestraInstante",
    "ResultadoSimulacion",
    "ErrorValidacion",
    "LIMITES",
    "ESTADO_LISTO",
    "ESTADO_MOVIMIENTO",
    "ESTADO_PAUSADO",
    "ESTADO_REPOSO",
]

# ---------------------------------------------------------------------------
# Estados del cuerpo (los usa la interfaz y el panel de resultados)
# ---------------------------------------------------------------------------
ESTADO_LISTO = "Listo para iniciar"
ESTADO_MOVIMIENTO = "En movimiento"
ESTADO_PAUSADO = "Pausado"
ESTADO_REPOSO = "En reposo"

# ---------------------------------------------------------------------------
# Límites de seguridad de los controles.
# Evitan escenas imposibles (por ejemplo 1e12 metros) y desbordes numéricos.
# ---------------------------------------------------------------------------
LIMITES: dict[str, tuple[float, float]] = {
    "masa": (0.01, 1000.0),
    "velocidad_inicial": (-200.0, 200.0),
    "aceleracion_configurada": (-50.0, 50.0),
    "fuerza_aplicada": (-5000.0, 5000.0),
    "gravedad": (0.0, 100.0),
    "tiempo_simulacion": (0.1, 120.0),
    "altura_inicial": (0.0, 200.0),
    "velocidad_vertical_inicial": (-100.0, 100.0),
    "posicion_inicial_x": (-500.0, 500.0),
}


class ErrorValidacion(ValueError):
    """Error con la lista completa de campos inválidos encontrados."""

    def __init__(self, errores: list[dict[str, str]]):
        self.errores = errores
        mensaje = "\n".join(f"• {e['campo']}: {e['mensaje']}" for e in errores)
        super().__init__(mensaje or "Datos inválidos")

    @property
    def texto(self) -> str:
        """Mensaje listo para mostrar en un cuadro de diálogo."""
        return "\n".join(f"• {e['campo']}: {e['mensaje']}" for e in self.errores)


# ---------------------------------------------------------------------------
# Parámetros de entrada
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ParametrosSimulacion:
    """
    Las siete variables configurables por el usuario (más dos opcionales).

    Se usa un ``dataclass`` inmutable: una vez creado el escenario los datos
    no cambian, lo que hace la simulación reproducible y segura frente a
    modificaciones accidentales desde la interfaz.
    """

    masa: float = 2.0                      # kg
    velocidad_inicial: float = 3.0         # m/s   (horizontal, v0)
    aceleracion_configurada: float = 0.0   # m/s²  (aceleración horizontal extra)
    fuerza_aplicada: float = 4.0           # N     (fuerza horizontal)
    gravedad: float = 9.81                 # m/s²
    tiempo_simulacion: float = 3.0         # s
    altura_inicial: float = 10.0           # m
    velocidad_vertical_inicial: float = 0.0  # m/s (0 por defecto: caída libre)
    posicion_inicial_x: float = 0.0        # m

    # ClassVar => no forma parte de los campos del dataclass
    ETIQUETAS: ClassVar[dict[str, tuple[str, str]]] = {
        "masa": ("Masa", "kg"),
        "velocidad_inicial": ("Velocidad inicial", "m/s"),
        "aceleracion_configurada": ("Aceleración configurada", "m/s²"),
        "fuerza_aplicada": ("Fuerza aplicada", "N"),
        "gravedad": ("Gravedad", "m/s²"),
        "tiempo_simulacion": ("Tiempo de simulación", "s"),
        "altura_inicial": ("Altura inicial", "m"),
        "velocidad_vertical_inicial": ("Velocidad vertical inicial", "m/s"),
        "posicion_inicial_x": ("Posición inicial X", "m"),
    }

    # ----------------------------- validación ----------------------------
    def validar(self) -> list[dict[str, str]]:
        """
        Devuelve la lista de errores encontrados (vacía si todo está bien).

        Se valida: número real y finito, rango permitido y las restricciones
        físicas (masa > 0, gravedad >= 0, altura >= 0, tiempo > 0).
        """
        errores: list[dict[str, str]] = []
        for campo, (etiqueta, unidad) in self.ETIQUETAS.items():
            valor = getattr(self, campo)
            if not isinstance(valor, (int, float, np.integer, np.floating)):
                errores.append({"campo": etiqueta, "mensaje": "debe ser un número."})
                continue
            if not math.isfinite(float(valor)):
                errores.append({"campo": etiqueta, "mensaje": "debe ser un número finito."})
                continue
            minimo, maximo = LIMITES[campo]
            if not (minimo <= float(valor) <= maximo):
                errores.append({
                    "campo": etiqueta,
                    "mensaje": f"debe estar entre {minimo:g} y {maximo:g} {unidad}.",
                })

        # Restricciones físicas específicas (mensajes explícitos para el usuario).
        # Si una regla física ya explica el problema, se descarta el mensaje
        # genérico de rango para no repetir dos veces el mismo campo.
        fisicos: list[dict[str, str]] = []
        if _es_numero(self.masa) and self.masa <= 0:
            fisicos.append({
                "campo": "Masa",
                "mensaje": "debe ser mayor que cero (la masa no puede ser nula ni negativa).",
            })
        if _es_numero(self.gravedad) and self.gravedad < 0:
            fisicos.append({
                "campo": "Gravedad",
                "mensaje": "no puede ser negativa; use 0 para simular ausencia de gravedad.",
            })
        if _es_numero(self.tiempo_simulacion) and self.tiempo_simulacion <= 0:
            fisicos.append({
                "campo": "Tiempo de simulación",
                "mensaje": "debe ser mayor que cero.",
            })
        if _es_numero(self.altura_inicial) and self.altura_inicial < 0:
            fisicos.append({
                "campo": "Altura inicial",
                "mensaje": "no puede ser negativa (el cuerpo no puede estar bajo el suelo).",
            })

        campos_fisicos = {e["campo"] for e in fisicos}
        errores = [e for e in errores if e["campo"] not in campos_fisicos]
        return _sin_repetidos(errores + fisicos)

    def validado(self) -> "ParametrosSimulacion":
        """Devuelve los parámetros si son válidos o lanza ``ErrorValidacion``."""
        errores = self.validar()
        if errores:
            raise ErrorValidacion(errores)
        return self

    # ------------------------------ utilidades ---------------------------
    def reemplazar(self, **cambios: float) -> "ParametrosSimulacion":
        """Copia los parámetros cambiando sólo los campos indicados."""
        return replace(self, **cambios)

    def a_diccionario(self) -> dict[str, float]:
        return {campo: float(getattr(self, campo)) for campo in self.ETIQUETAS}

    def describir(self) -> str:
        """Texto de una línea con todos los parámetros (para registros)."""
        return " | ".join(
            f"{etiqueta}: {getattr(self, campo):g} {unidad}"
            for campo, (etiqueta, unidad) in self.ETIQUETAS.items()
        )


def _es_numero(valor: Any) -> bool:
    """True si el valor es un número real finito."""
    return isinstance(valor, (int, float, np.integer, np.floating)) and math.isfinite(float(valor))


def _sin_repetidos(errores: list[dict[str, str]]) -> list[dict[str, str]]:
    """Quita errores duplicados conservando el orden."""
    vistos: set[tuple[str, str]] = set()
    unicos: list[dict[str, str]] = []
    for error in errores:
        clave = (error["campo"], error["mensaje"])
        if clave not in vistos:
            vistos.add(clave)
            unicos.append(error)
    return unicos


# ---------------------------------------------------------------------------
# Muestra instantánea (una "fotografía" del cuerpo en un instante t)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class MuestraInstante:
    """Valores físicos del cuerpo en un instante de tiempo."""

    tiempo: float
    x: float
    y: float
    vx: float
    vy: float
    velocidad: float          # módulo de la velocidad resultante
    energia_cinetica: float
    aceleracion_horizontal: float
    aceleracion_vertical: float   # = -g (apunta hacia abajo)
    en_suelo: bool
    fuerza_aplicada: float
    masa: float

    @property
    def acceleration_vertical(self) -> float:
        """Alias en inglés de ``aceleracion_vertical`` (compatibilidad)."""
        return self.aceleracion_vertical

    def a_diccionario(self) -> dict[str, Any]:
        return {
            "tiempo": self.tiempo,
            "x": self.x,
            "y": self.y,
            "vx": self.vx,
            "vy": self.vy,
            "velocidad": self.velocidad,
            "energia_cinetica": self.energia_cinetica,
            "aceleracion_horizontal": self.aceleracion_horizontal,
            "aceleracion_vertical": self.aceleracion_vertical,
            "en_suelo": self.en_suelo,
        }


# ---------------------------------------------------------------------------
# Modelo de movimiento
# ---------------------------------------------------------------------------
class ModeloMovimiento:
    """
    Encapsula las ecuaciones del movimiento y responde a dos preguntas:

    * ``evaluar(t)``:  ¿dónde y con qué velocidad está el cuerpo en el instante t?
    * ``simular()``:   la trayectoria completa para las gráficas.

    La animación 3D sólo llama a ``evaluar(t)``: nunca reimplementa fórmulas.
    """

    TOLERANCIA_SUELO = 1e-9

    def __init__(self, parametros: ParametrosSimulacion | None = None):
        self.parametros: ParametrosSimulacion = (parametros or ParametrosSimulacion()).validado()
        self._tiempo_caida = self._calcular_tiempo_caida()
        self._tiempo_final = min(self.parametros.tiempo_simulacion, self._tiempo_caida)

    # --------------------------- propiedades -----------------------------
    @property
    def aceleracion_horizontal(self) -> float:
        """ax = aceleración configurada + F/m  (segunda ley de Newton)."""
        p = self.parametros
        return p.aceleracion_configurada + p.fuerza_aplicada / p.masa

    @property
    def fuerza_equivalente(self) -> float:
        """Fuerza horizontal total equivalente: F = m · ax."""
        return self.parametros.masa * self.aceleracion_horizontal

    @property
    def tiempo_caida(self) -> float:
        """
        Tiempo teórico en llegar al suelo (puede ser ``inf`` si nunca cae).

        Resolviendo y(t) = 0:
            t = (vy0 + √(vy0² + 2·g·h0)) / g      con g > 0
        """
        return self._tiempo_caida

    @property
    def tiempo_final(self) -> float:
        """Duración efectiva de la simulación: min(tiempo pedido, caída)."""
        return self._tiempo_final

    @property
    def cae_al_suelo(self) -> bool:
        return math.isfinite(self._tiempo_caida) and self._tiempo_final >= self._tiempo_caida - 1e-12

    @property
    def altura_maxima(self) -> float:
        """
        Altura máxima alcanzada dentro del tiempo simulado.

        Sólo supera la altura inicial si el cuerpo se lanza hacia arriba; en
        ese caso el apogeo se busca dentro del intervalo realmente simulado.
        """
        p = self.parametros
        if p.gravedad <= 0 or p.velocidad_vertical_inicial <= 0:
            return p.altura_inicial
        t_apogeo = min(p.velocidad_vertical_inicial / p.gravedad, self._tiempo_final)
        return p.altura_inicial + p.velocidad_vertical_inicial * t_apogeo - 0.5 * p.gravedad * t_apogeo ** 2

    # ---------------------------- cálculos -------------------------------
    def _calcular_tiempo_caida(self) -> float:
        p = self.parametros
        # Caso 1: ya está en el suelo y no se lanza hacia arriba.
        if p.altura_inicial <= 0 and p.velocidad_vertical_inicial <= 0:
            return 0.0
        # Caso 2: sin gravedad -> sólo baja si se lanzó hacia abajo.
        if p.gravedad <= 0:
            if p.velocidad_vertical_inicial < 0:
                return p.altura_inicial / abs(p.velocidad_vertical_inicial)
            return math.inf
        # Caso 3: caída libre (con o sin velocidad vertical inicial).
        discriminante = p.velocidad_vertical_inicial ** 2 + 2.0 * p.gravedad * p.altura_inicial
        return (p.velocidad_vertical_inicial + math.sqrt(max(discriminante, 0.0))) / p.gravedad

    def _limitar_tiempo(self, tiempo: float) -> float:
        if not math.isfinite(tiempo):
            raise ErrorValidacion([{"campo": "Tiempo", "mensaje": "debe ser un número finito."}])
        return min(max(tiempo, 0.0), self._tiempo_final)

    def evaluar(self, tiempo: float) -> MuestraInstante:
        """
        Estado del cuerpo en el instante ``tiempo`` (segundos).

        El tiempo se recorta al intervalo [0, tiempo_final]; de esa forma una
        animación que se retrasa un fotograma nunca produce valores absurdos.
        """
        t = self._limitar_tiempo(tiempo)
        p = self.parametros
        ax = self.aceleracion_horizontal

        # ``contacto``: el cuerpo ya está sobre el suelo (y = 0).
        contacto = self.cae_al_suelo and t >= self._tiempo_caida - self.TOLERANCIA_SUELO
        # ``detenido``: ya pasó el instante del impacto (el movimiento vertical
        # se detuvo; en el instante exacto del choque aún se reporta la
        # velocidad de impacto).
        detenido = self.cae_al_suelo and t > self._tiempo_caida + self.TOLERANCIA_SUELO

        x = p.posicion_inicial_x + p.velocidad_inicial * t + 0.5 * ax * t * t
        y = p.altura_inicial + p.velocidad_vertical_inicial * t - 0.5 * p.gravedad * t * t

        vx = p.velocidad_inicial + ax * t
        vy = p.velocidad_vertical_inicial - p.gravedad * t

        # El cuerpo no atraviesa el suelo: nunca hay alturas negativas.
        if y < 0.0:
            y = 0.0
        if detenido:
            y = 0.0
            vy = 0.0

        velocidad = math.hypot(vx, vy)
        energia = 0.5 * p.masa * velocidad * velocidad

        return MuestraInstante(
            tiempo=t,
            x=x,
            y=y,
            vx=vx,
            vy=vy,
            velocidad=velocidad,
            energia_cinetica=energia,
            aceleracion_horizontal=ax,
            aceleracion_vertical=-p.gravedad,
            en_suelo=contacto,
            fuerza_aplicada=p.fuerza_aplicada,
            masa=p.masa,
        )

    def simular(self, muestras: int = 601) -> "ResultadoSimulacion":
        """
        Calcula la trayectoria completa con NumPy (vectorizado).

        Devuelve un ``ResultadoSimulacion`` con las series temporales listas
        para graficar y un resumen numérico del experimento.
        """
        if muestras < 2:
            raise ValueError("Se necesitan al menos dos muestras para graficar.")
        p = self.parametros
        t_fin = self._tiempo_final

        tiempos = np.linspace(0.0, t_fin, num=int(muestras)) if t_fin > 0 else np.zeros(2)
        ax = self.aceleracion_horizontal

        x = p.posicion_inicial_x + p.velocidad_inicial * tiempos + 0.5 * ax * tiempos ** 2
        y = p.altura_inicial + p.velocidad_vertical_inicial * tiempos - 0.5 * p.gravedad * tiempos ** 2
        vx = p.velocidad_inicial + ax * tiempos
        vy = p.velocidad_vertical_inicial - p.gravedad * tiempos

        # Nadie atraviesa el suelo.
        y = np.maximum(y, 0.0)
        contacto = np.zeros_like(tiempos, dtype=bool)
        if self.cae_al_suelo:
            contacto = tiempos >= self._tiempo_caida - self.TOLERANCIA_SUELO
            # Sólo se anula la velocidad vertical *después* del impacto; en el
            # instante exacto del choque se conserva la velocidad de impacto.
            detenido = tiempos > self._tiempo_caida + self.TOLERANCIA_SUELO
            y[contacto] = 0.0
            vy[detenido] = 0.0
        y[0] = p.altura_inicial  # exactitud en el instante inicial

        velocidad = np.hypot(vx, vy)
        energia = 0.5 * p.masa * velocidad ** 2

        velocidad_impacto = 0.0
        if self.cae_al_suelo and math.isfinite(self._tiempo_caida):
            velocidad_impacto = abs(p.velocidad_vertical_inicial - p.gravedad * self._tiempo_caida)

        return self._construir_resultado(
            tiempos=tiempos,
            x=x,
            y=y,
            vx=vx,
            vy=vy,
            velocidad=velocidad,
            energia=energia,
            en_suelo=contacto,
            velocidad_impacto=velocidad_impacto,
        )

    # ------------------------- constructor del resultado -----------------
    def _construir_resultado(
        self,
        tiempos: np.ndarray,
        x: np.ndarray,
        y: np.ndarray,
        vx: np.ndarray,
        vy: np.ndarray,
        velocidad: np.ndarray,
        energia: np.ndarray,
        en_suelo: np.ndarray,
        velocidad_impacto: float,
    ) -> "ResultadoSimulacion":
        p = self.parametros
        return ResultadoSimulacion(
            parametros=p,
            tiempos=tiempos,
            x=x,
            y=y,
            vx=vx,
            vy=vy,
            velocidad=velocidad,
            energia_cinetica=energia,
            aceleracion_horizontal=self.aceleracion_horizontal,
            aceleracion_vertical=-p.gravedad,
            tiempo_total=float(self._tiempo_final),
            tiempo_caida=float(self._tiempo_caida),
            llego_al_suelo=bool(self.cae_al_suelo),
            altura_maxima=float(max(self.altura_maxima, float(np.max(y)) if y.size else 0.0)),
            desplazamiento_horizontal=float(x[-1] - p.posicion_inicial_x),
            velocidad_horizontal_final=float(vx[-1]),
            velocidad_vertical_final=float(vy[-1]),
            velocidad_final=float(velocidad[-1]),
            velocidad_impacto=float(velocidad_impacto),
            energia_cinetica_final=float(energia[-1]),
            energia_cinetica_maxima=float(np.max(energia)) if energia.size else 0.0,
            en_suelo=bool(en_suelo[-1]) if en_suelo.size else False,
        )


# ---------------------------------------------------------------------------
# Resultado completo de una simulación
# ---------------------------------------------------------------------------
@dataclass
class ResultadoSimulacion:
    """Series temporales + resumen numérico de una simulación."""

    parametros: ParametrosSimulacion
    tiempos: np.ndarray
    x: np.ndarray
    y: np.ndarray
    vx: np.ndarray
    vy: np.ndarray
    velocidad: np.ndarray
    energia_cinetica: np.ndarray
    aceleracion_horizontal: float
    aceleracion_vertical: float
    tiempo_total: float
    tiempo_caida: float
    llego_al_suelo: bool
    altura_maxima: float
    desplazamiento_horizontal: float
    velocidad_horizontal_final: float
    velocidad_vertical_final: float
    velocidad_final: float
    velocidad_impacto: float
    energia_cinetica_final: float
    energia_cinetica_maxima: float
    en_suelo: bool
    metadatos: dict[str, Any] = field(default_factory=dict)

    # ------------------------------ resumen ------------------------------
    def resumen(self) -> dict[str, float]:
        """Valores escalares del experimento (para la tabla comparativa)."""
        return {
            "masa": self.parametros.masa,
            "velocidad_inicial": self.parametros.velocidad_inicial,
            "fuerza_aplicada": self.parametros.fuerza_aplicada,
            "aceleracion_horizontal": self.aceleracion_horizontal,
            "tiempo_caida": self.tiempo_caida,
            "tiempo_simulado": self.tiempo_total,
            "desplazamiento_horizontal": self.desplazamiento_horizontal,
            "velocidad_final": self.velocidad_final,
            "velocidad_horizontal_final": self.velocidad_horizontal_final,
            "velocidad_vertical_final": self.velocidad_vertical_final,
            "velocidad_impacto": self.velocidad_impacto,
            "gravedad": self.parametros.gravedad,
            "altura_inicial": self.parametros.altura_inicial,
            "altura_maxima": self.altura_maxima,
            "energia_cinetica_final": self.energia_cinetica_final,
            "energia_cinetica_maxima": self.energia_cinetica_maxima,
            "llego_al_suelo": float(self.llego_al_suelo),
        }

    # ------------------------- utilidades de series ----------------------
    @property
    def tiempo_efectivo(self) -> float:
        return self.tiempo_total

    def indice_mas_cercano(self, tiempo: float) -> int:
        """Índice de la muestra más próxima a ``tiempo`` (búsqueda binaria)."""
        return int(np.clip(np.searchsorted(self.tiempos, tiempo), 0, len(self.tiempos) - 1))

    def muestra_en(self, tiempo: float) -> MuestraInstante:
        """Interpola (linealmente) el estado del cuerpo en un instante."""
        i = self.indice_mas_cercano(tiempo)
        return MuestraInstante(
            tiempo=float(self.tiempos[i]),
            x=float(self.x[i]),
            y=float(self.y[i]),
            vx=float(self.vx[i]),
            vy=float(self.vy[i]),
            velocidad=float(self.velocidad[i]),
            energia_cinetica=float(self.energia_cinetica[i]),
            aceleracion_horizontal=float(self.aceleracion_horizontal),
            aceleracion_vertical=float(self.aceleracion_vertical),
            en_suelo=bool(self.y[i] <= 0.0),
            fuerza_aplicada=float(self.parametros.fuerza_aplicada),
            masa=float(self.parametros.masa),
        )

    @property
    def formula_horizontal(self) -> str:
        return (
            f"ax = {self.parametros.aceleracion_configurada:g} + "
            f"{self.parametros.fuerza_aplicada:g}/{self.parametros.masa:g} = "
            f"{self.aceleracion_horizontal:.3f} m/s²"
        )

    def __repr__(self) -> str:  # pragma: no cover - sólo depuración
        return (
            f"<ResultadoSimulacion m={self.parametros.masa:g} kg, "
            f"t_caida={self.tiempo_caida:.3f} s, x={self.desplazamiento_horizontal:.2f} m>"
        )
