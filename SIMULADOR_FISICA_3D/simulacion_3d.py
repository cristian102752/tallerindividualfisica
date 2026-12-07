"""
simulacion_3d.py
=========================================================================
Escenario tridimensional del simulador, construido con **VPython**.

Contenido de la escena:
    * suelo oscuro con cuadrícula métrica de referencia;
    * ejes X, Y, Z con sus etiquetas y colores;
    * esfera con iluminación, brillo y halo (el cuerpo en movimiento);
    * sombra proyectada sobre el suelo y línea vertical de altura;
    * trayectoria del cuerpo (curva que crece mientras avanza);
    * flechas de velocidad, aceleración, fuerza y gravedad;
    * panel flotante (HUD) con los valores en tiempo real.

VPython muestra la escena en una pestaña del navegador y se comunica con
Python por un servidor local. Este módulo importa VPython **de forma
perezosa**: si la librería no está instalada, el programa puede seguir
funcionando (la interfaz usa ``EscenarioSin3D`` y avisa al usuario).

Todas las posiciones se manejan en metros y sin reescalar el mundo: 1 unidad
VPython = 1 metro.
=========================================================================
"""

from __future__ import annotations

import contextlib
import math
import sys
import threading
from typing import Any, Iterator

from fisica import MuestraInstante, ModeloMovimiento, ResultadoSimulacion

__all__ = [
    "Entorno3DNoDisponible",
    "Escenario3DBase",
    "EscenarioFisica3D",
    "EscenarioSin3D",
    "crear_escenario",
    "MODOS_CAMARA",
    "sin_manejadores_de_senales",
]

MODOS_CAMARA = {
    "general": "Vista general (3/4)",
    "lateral": "Vista lateral (x–y)",
    "frontal": "Vista frontal (z–y)",
    "aerea": "Vista aérea",
    "seguir": "Cámara que sigue al cuerpo",
}


class Entorno3DNoDisponible(RuntimeError):
    """Se lanza cuando VPython no puede iniciarse en este equipo."""


# ---------------------------------------------------------------------------
# Interfaz común de los escenarios (real y de reserva)
# ---------------------------------------------------------------------------
class Escenario3DBase:
    """Contrato mínimo que la interfaz espera de un escenario 3D."""

    disponible: bool = False
    mensaje: str = ""

    def preparar(self, modelo: ModeloMovimiento, resultado: ResultadoSimulacion | None = None) -> None:
        """Coloca el cuerpo en la posición inicial y ajusta la escena."""

    def actualizar(self, muestra: MuestraInstante) -> None:  # pragma: no cover - interfaz
        """Dibuja el cuerpo y los vectores en el instante indicado."""

    def limpiar_trayectoria(self) -> None:
        """Borra la trayectoria dibujada sin mover el cuerpo."""

    def configurar_camara(self, modo: str) -> None:
        """Cambia el punto de vista de la cámara."""

    def actualizar_parametros_visuales(self, modelo: ModeloMovimiento) -> None:
        """Ajusta escalas y flechas a un nuevo conjunto de parámetros."""

    def cerrar(self) -> None:
        """Libera recursos al cerrar la aplicación."""

    @property
    def url(self) -> str:
        """Dirección web de la escena (vacía si no hay escena)."""
        return ""


class EscenarioSin3D(Escenario3DBase):
    """Escenario "vacío" que permite usar el simulador sin VPython."""

    disponible = False

    def __init__(self, mensaje: str = "Visualización 3D no disponible."):
        self.mensaje = mensaje
        self.llamadas = 0

    def preparar(self, modelo: ModeloMovimiento, resultado: ResultadoSimulacion | None = None) -> None:
        self.llamadas += 1

    def actualizar(self, muestra: MuestraInstante) -> None:
        self.llamadas += 1

    def limpiar_trayectoria(self) -> None:
        self.llamadas += 1

    def configurar_camara(self, modo: str) -> None:
        self.llamadas += 1

    def actualizar_parametros_visuales(self, modelo: ModeloMovimiento) -> None:
        self.llamadas += 1

    def cerrar(self) -> None:
        pass


# ---------------------------------------------------------------------------
# Utilidad: importar VPython desde un hilo secundario
# ---------------------------------------------------------------------------
@contextlib.contextmanager
def sin_manejadores_de_senales() -> Iterator[None]:
    """
    Desactiva temporalmente ``signal.signal`` durante la carga de VPython.

    VPython, al iniciar su servidor web (módulo ``no_notebook``), instala un
    manejador de SIGINT con ``signal.signal``. Python sólo permite eso en el
    hilo principal. Como la escena se construye en segundo plano para que la
    ventana no se congele mientras el navegador se conecta, se evita esa
    instalación (en una aplicación de escritorio con Tkinter el Ctrl+C lo
    gestiona el propio sistema y no se necesita ese manejador).

    Si VPython se importa desde el hilo principal, esta función no tiene
    ningún efecto apreciable: restaura ``signal.signal`` al terminar.
    """
    import signal

    original = signal.signal

    def _ignorar(*args: Any, **kwargs: Any) -> None:
        return None

    signal.signal = _ignorar  # type: ignore[assignment]
    try:
        yield
    finally:
        signal.signal = original  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# Escenario real con VPython
# ---------------------------------------------------------------------------
class EscenarioFisica3D(Escenario3DBase):
    """Escena tridimensional completa del simulador."""

    disponible = True

    # Paleta de la escena
    COLOR_ESPACIO = (0.031, 0.055, 0.110)
    COLOR_PISO = (0.075, 0.098, 0.145)
    COLOR_LINEA = (0.196, 0.250, 0.345)
    COLOR_CUERPO = (0.164, 0.784, 0.925)
    COLOR_TRAZO = (0.984, 0.749, 0.208)
    COLOR_VELOCIDAD = (0.220, 0.898, 0.973)
    COLOR_ACELERACION = (0.976, 0.549, 0.208)
    COLOR_FUERZA = (0.937, 0.400, 0.855)
    COLOR_GRAVEDAD = (0.988, 0.855, 0.235)
    COLOR_EJE_X = (0.968, 0.400, 0.400)
    COLOR_EJE_Y = (0.400, 0.870, 0.470)
    COLOR_EJE_Z = (0.400, 0.640, 0.970)

    def __init__(self, ancho: int = 1180, alto: int = 720) -> None:
        # La importación y la creación de objetos se hacen dentro del contexto
        # que desactiva los manejadores de señal (ver explicación arriba):
        # VPython los instala al iniciar su servidor y eso no está permitido
        # desde un hilo secundario.
        with sin_manejadores_de_senales():
            try:
                import vpython as vp  # importación perezosa a propósito
            except Exception as error:  # pragma: no cover - depende del equipo
                raise Entorno3DNoDisponible(
                    "No se pudo iniciar VPython. Instale las dependencias con:\n"
                    "    pip install -r requirements.txt\n"
                    f"Detalle técnico: {error}"
                ) from error
            self._inicializar(vp, ancho, alto)

    def _inicializar(self, vp: Any, ancho: int, alto: int) -> None:
        """Configura y construye todos los objetos de la escena."""
        self.vp = vp
        self.vec = vp.vec
        self.escena = vp.scene
        self.mensaje = "Escena 3D activa (VPython en el navegador)."

        # ------------------------- parámetros de la cámara --------------
        self._extension = 14.0
        self._centro = self.vec(0, 5, 0)
        self._modo_camara = "general"
        self._seguir = False
        self._radio_cuerpo = 0.28
        self._escala_velocidad = 1.0
        self._escala_aceleracion = 1.0
        self._escala_fuerza = 1.0
        self._largo_gravedad = 1.4
        self._ultimo_punto: Any = None
        self._objetos_entorno: list[Any] = []
        self._max_puntos_trazo = 4000
        self._puntos_trazo = 0

        self._configurar_escena(ancho, alto)
        self._construir_cuerpo()
        self._construir_vectores()
        self._construir_panel_flotante()

    # ------------------------------------------------------------------
    # Configuración inicial
    # ------------------------------------------------------------------
    def _configurar_escena(self, ancho: int, alto: int) -> None:
        vp = self.vp
        escena = self.escena
        escena.title = (
            "<b>SIMULADOR 3D DE FÍSICA</b> — Movimiento de los cuerpos y caída libre "
            "<i>(SENA · ADSO)</i>"
        )
        escena.width = int(ancho)
        escena.height = int(alto)
        escena.background = vp.vec(*self.COLOR_ESPACIO)
        escena.autoscale = False
        escena.userspin = True          # el usuario puede girar con el ratón
        escena.userzoom = True          # la rueda hace zoom
        escena.userpan = True
        escena.center = self._centro
        escena.range = 16
        escena.fov = 0.75
        escena.ambient = vp.vec(0.42, 0.44, 0.5)
        try:
            escena.lights = [vp.vec(0.8, 1.0, 0.9), vp.vec(-0.7, 0.5, -0.6)]
        except Exception:  # pragma: no cover - versiones antiguas
            pass
        escena.caption = (
            "<div style='font-family:Segoe UI,Arial;font-size:12px;color:#cbd5e1'>"
            "Arrastrar con el ratón = girar la escena · rueda = acercar/alejar · "
            "clic derecho = desplazar"
            "</div>"
        )

        # Piso de gran tamaño (no cambia entre experimentos)
        self.piso = vp.box(
            pos=vp.vec(0, -0.06, 0),
            size=vp.vec(500, 0.1, 500),
            color=vp.vec(*self.COLOR_PISO),
            shininess=0.05,
        )
        # Cuadrícula y ejes: se rehacen cuando cambia la escala del experimento
        self._reconstruir_entorno(14.0, 0.0)

    # ------------------------------------------------------------------
    def _reconstruir_entorno(self, extension: float, centro_x: float) -> None:
        """Dibuja cuadrícula métrica y ejes del tamaño adecuado."""
        vp = self.vp
        for objeto in self._objetos_entorno:
            try:
                objeto.delete()
            except Exception:  # pragma: no cover - ya eliminado
                pass
        self._objetos_entorno.clear()

        lado = float(min(max(extension * 1.15, 12.0), 260.0))
        paso = 1.0 if lado <= 34 else 5.0
        lineas = int(lado // paso)
        color_linea = vp.vec(*self.COLOR_LINEA)
        color_linea_clara = vp.vec(*[min(1.0, c + 0.07) for c in self.COLOR_LINEA])
        alto_linea = 0.006
        grosor = 0.03 if paso == 1.0 else 0.07

        for i in range(-lineas, lineas + 1):
            desplazamiento = centro_x + i * paso
            color = color_linea_clara if i == 0 else color_linea
            # líneas paralelas al eje X
            self._objetos_entorno.append(vp.box(
                pos=vp.vec(centro_x, alto_linea, i * paso),
                size=vp.vec(2 * lado, 0.012, grosor),
                color=color,
            ))
            # líneas paralelas al eje Z
            self._objetos_entorno.append(vp.box(
                pos=vp.vec(desplazamiento, alto_linea, 0),
                size=vp.vec(grosor, 0.012, 2 * lado),
                color=color,
            ))

        # ------------------------------------------------ ejes X, Y, Z
        largo_eje = float(min(lado * 0.55, 9.0))
        self._objetos_entorno.extend([
            vp.arrow(pos=vp.vec(0, 0.01, 0), axis=vp.vec(largo_eje, 0, 0),
                     shaftwidth=largo_eje * 0.018, color=vp.vec(*self.COLOR_EJE_X)),
            vp.arrow(pos=vp.vec(0, 0.01, 0), axis=vp.vec(0, largo_eje, 0),
                     shaftwidth=largo_eje * 0.018, color=vp.vec(*self.COLOR_EJE_Y)),
            vp.arrow(pos=vp.vec(0, 0.01, 0), axis=vp.vec(0, 0, largo_eje),
                     shaftwidth=largo_eje * 0.018, color=vp.vec(*self.COLOR_EJE_Z)),
            vp.label(pos=vp.vec(0, 0.01, 0), text="X", height=13,
                     color=vp.vec(*self.COLOR_EJE_X), box=False, opacity=0),
            vp.label(pos=vp.vec(0, 0.01, 0), text="Y", height=13,
                     color=vp.vec(*self.COLOR_EJE_Y), box=False, opacity=0),
            vp.label(pos=vp.vec(0, 0.01, 0), text="Z", height=13,
                     color=vp.vec(*self.COLOR_EJE_Z), box=False, opacity=0),
        ])
        # Las etiquetas se separan un poco del extremo de cada eje
        self._objetos_entorno[-3].pos = vp.vec(largo_eje * 1.05, 0.45, 0)
        self._objetos_entorno[-2].pos = vp.vec(0, largo_eje * 1.05, 0)
        self._objetos_entorno[-1].pos = vp.vec(0, 0.5, largo_eje * 1.05)

        # Etiqueta del origen
        self._objetos_entorno.append(vp.label(
            pos=vp.vec(-0.9, 0.35, 0), text="0", height=11,
            color=vp.vec(0.65, 0.72, 0.85), box=False, opacity=0,
        ))

    # ------------------------------------------------------------------
    def _construir_cuerpo(self) -> None:
        """Esfera, halo, sombra, trayectoria y línea de altura."""
        vp = self.vp
        radio = self._radio_cuerpo

        self.esfera = vp.sphere(
            pos=vp.vec(0, 10, 0),
            radius=radio,
            color=vp.vec(*self.COLOR_CUERPO),
            shininess=0.9,
            emissive=False,
        )
        self.halo = vp.sphere(
            pos=vp.vec(0, 10, 0),
            radius=radio * 1.45,
            color=vp.vec(*self.COLOR_CUERPO),
            opacity=0.13,
            emissive=True,
            shininess=0.0,
        )
        self.sombra = vp.cylinder(
            pos=vp.vec(0, 0.015, 0),
            axis=vp.vec(0, 0.02, 0),
            radius=radio * 0.85,
            color=vp.vec(0, 0, 0),
            opacity=0.35,
            emissive=False,
            shininess=0.0,
        )
        self.trayectoria = vp.curve(
            color=vp.vec(*self.COLOR_TRAZO),
            radius=max(radio * 0.09, 0.015),
            retain=int(self._max_puntos_trazo),
        )
        self.linea_altura = vp.curve(
            pos=[vp.vec(0, 10, 0), vp.vec(0, 0, 0)],
            color=vp.vec(0.38, 0.86, 0.60),
            radius=max(radio * 0.035, 0.008),
            opacity=0.75,
        )
        self.marca_inicial = vp.ring(
            pos=vp.vec(0, 0.02, 0),
            axis=vp.vec(0, 1, 0),
            radius=radio * 1.3,
            thickness=max(radio * 0.1, 0.01),
            color=vp.vec(0.55, 0.62, 0.75),
            opacity=0.85,
        )
        self.etiqueta_altura = vp.label(
            pos=vp.vec(0, 10.6, 0),
            text="h = 10.00 m",
            height=12,
            color=vp.vec(0.85, 0.95, 1.0),
            box=True,
            opacity=0.55,
            border=6,
            font="sans",
        )

    # ------------------------------------------------------------------
    def _construir_vectores(self) -> None:
        """Flechas de velocidad, aceleración, fuerza y gravedad."""
        vp = self.vp
        radio = self._radio_cuerpo
        comun = dict(
            shaftwidth=max(radio * 0.11, 0.012),
            headwidth=max(radio * 0.34, 0.045),
            headlength=max(radio * 0.42, 0.055),
            emissive=False,
        )

        self.flecha_velocidad = vp.arrow(
            pos=vp.vec(0, 10, 0), axis=vp.vec(1, 0, 0),
            color=vp.vec(*self.COLOR_VELOCIDAD), **comun,
        )
        self.flecha_aceleracion = vp.arrow(
            pos=vp.vec(0, 10, 0), axis=vp.vec(1, 0, 0),
            color=vp.vec(*self.COLOR_ACELERACION), **comun,
        )
        self.flecha_fuerza = vp.arrow(
            pos=vp.vec(0, 10, 0), axis=vp.vec(1, 0, 0),
            color=vp.vec(*self.COLOR_FUERZA), **comun,
        )
        self.flecha_gravedad = vp.arrow(
            pos=vp.vec(0, 10, 0), axis=vp.vec(0, -1.4, 0),
            color=vp.vec(*self.COLOR_GRAVEDAD), **comun,
        )

        self.etiqueta_velocidad = vp.label(
            pos=vp.vec(0, 0, 0),
            text="v = 0.0 m/s", height=11, color=vp.vec(*self.COLOR_VELOCIDAD),
            box=False, opacity=0, line=False,
        )
        self.etiqueta_aceleracion = vp.label(
            pos=vp.vec(0, 0, 0),
            text="a = 0.0 m/s²", height=11, color=vp.vec(*self.COLOR_ACELERACION),
            box=False, opacity=0, line=False,
        )
        self.etiqueta_fuerza = vp.label(
            pos=vp.vec(0, 0, 0),
            text="F = 0.0 N", height=11, color=vp.vec(*self.COLOR_FUERZA),
            box=False, opacity=0, line=False,
        )
        self.etiqueta_gravedad = vp.label(
            pos=vp.vec(0, 0, 0),
            text="g = 9.81 m/s²", height=11, color=vp.vec(*self.COLOR_GRAVEDAD),
            box=False, opacity=0, line=False,
        )
        for flecha in (self.flecha_velocidad, self.flecha_aceleracion,
                       self.flecha_fuerza, self.flecha_gravedad):
            flecha.visible = False

    # ------------------------------------------------------------------
    def _construir_panel_flotante(self) -> None:
        """HUD fijo en la esquina superior izquierda de la escena."""
        vp = self.vp
        self.hud = vp.label(
            pos=vp.vec(14, 14, 0),
            pixel_pos=True,
            align="left",
            text="Simulación lista",
            height=13,
            color=vp.vec(0.85, 0.92, 1.0),
            box=False,
            opacity=0,
            line=False,
        )
        self.leyenda = vp.label(
            pos=vp.vec(14, 96, 0),
            pixel_pos=True,
            align="left",
            text=(
                "—— Velocidad        —— Aceleración\n"
                "—— Fuerza aplicada  —— Gravedad"
            ),
            height=11,
            color=vp.vec(0.70, 0.78, 0.90),
            box=False,
            opacity=0,
            line=False,
        )

    # ------------------------------------------------------------------
    # API pública
    # ------------------------------------------------------------------
    def actualizar_parametros_visuales(self, modelo: ModeloMovimiento) -> None:
        """Ajusta el tamaño del cuerpo y las escalas de los vectores."""
        resultado = modelo.simular()
        p = modelo.parametros

        x_min = float(min(resultado.x.min(), p.posicion_inicial_x))
        x_max = float(max(resultado.x.max(), p.posicion_inicial_x))
        y_max = float(max(resultado.y.max(), p.altura_inicial, 1.0))
        ancho = max(x_max - x_min, 4.0)
        extension = max(ancho + 4.0, y_max * 1.25, 8.0)

        self._extension = extension
        self._centro = self.vec(
            (x_min + x_max) / 2.0,
            min(y_max * 0.5 + 1.0, extension * 0.7),
            0,
        )
        self._radio_cuerpo = float(min(max(extension * 0.022, 0.12), 0.55))

        # --- escalas de los vectores (para que siempre se vean razonables)
        velocidad_max = max(
            float(abs(resultado.vx).max()), float(abs(resultado.vy).max()), 1.0
        )
        aceleracion_max = max(abs(modelo.aceleracion_horizontal), p.gravedad, 1.0)
        fuerza_max = max(abs(p.fuerza_aplicada), 1.0)

        self._escala_velocidad = 2.8 / velocidad_max
        self._escala_aceleracion = 2.0 / aceleracion_max
        self._escala_fuerza = 2.0 / fuerza_max
        self._largo_gravedad = float(min(max(1.0 * p.gravedad / 9.81, 0.0), 3.2))

        # --- geometría dependiente del tamaño
        self.esfera.radius = self._radio_cuerpo
        self.halo.radius = self._radio_cuerpo * 1.45
        self.trayectoria.radius = max(self._radio_cuerpo * 0.09, 0.012)
        self.linea_altura.radius = max(self._radio_cuerpo * 0.035, 0.007)
        self.marca_inicial.radius = self._radio_cuerpo * 1.3
        self.marca_inicial.thickness = max(self._radio_cuerpo * 0.1, 0.008)
        self.sombra.radius = self._radio_cuerpo * 0.85
        for flecha in (self.flecha_velocidad, self.flecha_aceleracion,
                       self.flecha_fuerza, self.flecha_gravedad):
            flecha.shaftwidth = max(self._radio_cuerpo * 0.11, 0.012)
            flecha.headwidth = max(self._radio_cuerpo * 0.34, 0.045)
            flecha.headlength = max(self._radio_cuerpo * 0.42, 0.055)

        self._reconstruir_entorno(extension, (x_min + x_max) / 2.0)
        self.escena.center = self._centro
        self.escena.range = extension * 1.15
        self.configurar_camara(self._modo_camara)

    def preparar(self, modelo: ModeloMovimiento, resultado: ResultadoSimulacion | None = None) -> None:
        """Reinicia la escena con los parámetros del experimento actual."""
        self.actualizar_parametros_visuales(modelo)
        p = modelo.parametros

        inicio = self.vec(p.posicion_inicial_x, p.altura_inicial, 0)
        self.esfera.pos = inicio
        self.halo.pos = inicio
        self.sombra.pos = self.vec(p.posicion_inicial_x, 0.015, 0)
        self.marca_inicial.pos = self.vec(p.posicion_inicial_x, 0.02, 0)

        self.limpiar_trayectoria()
        self.linea_altura.modify(0, pos=inicio)
        self.linea_altura.modify(1, pos=self.vec(p.posicion_inicial_x, 0, 0))

        self.etiqueta_altura.pos = inicio + self.vec(0, self._radio_cuerpo * 2.1, 0)
        self.etiqueta_altura.text = f"h = {p.altura_inicial:.2f} m"

        self.etiqueta_gravedad.text = f"g = {p.gravedad:.2f} m/s²"
        self.etiqueta_fuerza.text = f"F = {p.fuerza_aplicada:.1f} N"
        self.etiqueta_aceleracion.text = (
            f"a = {modelo.aceleracion_horizontal:.2f} m/s²"
        )
        self.etiqueta_velocidad.text = (
            f"v₀ = {p.velocidad_inicial:.1f} m/s"
        )
        self.hud.text = (
            f"t = 0.00 s\n"
            f"x = {p.posicion_inicial_x:.2f} m   y = {p.altura_inicial:.2f} m\n"
            f"vx = {p.velocidad_inicial:.2f} m/s   vy = {p.velocidad_vertical_inicial:.2f} m/s\n"
            f"|v| = {abs(p.velocidad_inicial):.2f} m/s   Ec = 0.00 J"
        )
        self.actualizar(modelo.evaluar(0.0))

    def limpiar_trayectoria(self) -> None:
        """Borra la curva de trayectoria y deja marcado el punto actual."""
        try:
            self.trayectoria.clear()
        except Exception:  # pragma: no cover - versiones antiguas
            self.trayectoria.visible = False
            self.trayectoria = self.vp.curve(
                color=self.vec(*self.COLOR_TRAZO),
                radius=max(self._radio_cuerpo * 0.09, 0.012),
            )
        self._puntos_trazo = 0
        self._ultimo_punto = None

    # ------------------------------------------------------------------
    def actualizar(self, muestra: MuestraInstante) -> None:
        """Dibuja el cuerpo y actualiza vectores, sombra y HUD."""
        radio = self._radio_cuerpo
        posicion = self.vec(muestra.x, muestra.y, 0)

        # ------------------------------------------------ cuerpo y entorno
        self.esfera.pos = posicion
        self.halo.pos = posicion
        self.sombra.pos = self.vec(muestra.x, 0.015, 0)
        factor_sombra = 1.0 / (1.0 + muestra.y * 0.12)
        self.sombra.radius = max(radio * 0.35, radio * 0.9 * factor_sombra)
        self.sombra.opacity = 0.10 + 0.28 * factor_sombra

        self.linea_altura.modify(0, pos=posicion)
        self.linea_altura.modify(1, pos=self.vec(muestra.x, 0, 0))

        self.etiqueta_altura.pos = posicion + self.vec(0, radio * 2.2, 0)
        self.etiqueta_altura.text = f"h = {muestra.y:.2f} m"

        # ---------------------------------------------------- trayectoria
        if self._ultimo_punto is None or (posicion - self._ultimo_punto).mag > max(radio * 0.12, 0.02):
            if self._puntos_trazo < self._max_puntos_trazo:
                self.trayectoria.append(pos=posicion)
                self._puntos_trazo += 1
                self._ultimo_punto = posicion

        # ------------------------------------------------------- vectores
        self._dibujar_vector(
            flecha=self.flecha_velocidad,
            etiqueta=self.etiqueta_velocidad,
            origen=posicion,
            componentes=(muestra.vx, muestra.vy),
            escala=self._escala_velocidad,
            texto=f"|v| = {muestra.velocidad:.2f} m/s",
            desfase_z=radio * 0.9,
        )
        self._dibujar_vector(
            flecha=self.flecha_aceleracion,
            etiqueta=self.etiqueta_aceleracion,
            origen=posicion,
            componentes=(muestra.aceleracion_horizontal, muestra.aceleracion_vertical),
            escala=self._escala_aceleracion,
            texto=f"a = {math.hypot(muestra.aceleracion_horizontal, muestra.aceleracion_vertical):.2f} m/s²",
            desfase_z=-radio * 0.9,
        )
        self._dibujar_vector(
            flecha=self.flecha_fuerza,
            etiqueta=self.etiqueta_fuerza,
            origen=posicion,
            componentes=(muestra.fuerza_aplicada, 0.0),
            escala=self._escala_fuerza,
            texto=f"F = {muestra.fuerza_aplicada:.1f} N",
            desfase_z=-radio * 1.8,
        )

        # La gravedad actúa siempre hacia abajo (salvo g = 0)
        if self._largo_gravedad > 0.02:
            self.flecha_gravedad.visible = True
            self.flecha_gravedad.pos = posicion + self.vec(radio * 1.4, 0, 0)
            self.flecha_gravedad.axis = self.vec(0, -self._largo_gravedad, 0)
            self.etiqueta_gravedad.visible = True
            self.etiqueta_gravedad.pos = (
                posicion + self.vec(radio * 1.4, -self._largo_gravedad - radio * 0.8, 0)
            )
        else:
            self.flecha_gravedad.visible = False
            self.etiqueta_gravedad.visible = False

        # ------------------------------------------------------------ HUD
        self.hud.text = (
            f"t = {muestra.tiempo:.2f} s\n"
            f"x = {muestra.x:.2f} m   y = {muestra.y:.2f} m\n"
            f"vx = {muestra.vx:.2f} m/s   vy = {muestra.vy:.2f} m/s\n"
            f"|v| = {muestra.velocidad:.2f} m/s   Ec = {muestra.energia_cinetica:.2f} J"
        )

        # -------------------------------------------------------- cámara
        if self._seguir:
            self.escena.center = self.vec(
                muestra.x,
                max(muestra.y * 0.6, self._extension * 0.08),
                0,
            )

    # ------------------------------------------------------------------
    def _dibujar_vector(
        self,
        flecha: Any,
        etiqueta: Any,
        origen: Any,
        componentes: tuple[float, float],
        escala: float,
        texto: str,
        desfase_z: float = 0.0,
    ) -> None:
        """Dibuja una flecha desde el cuerpo con su etiqueta."""
        componente_x, componente_y = componentes
        magnitud = math.hypot(componente_x, componente_y)
        if magnitud * escala < 0.02:  # demasiado pequeña: se oculta
            flecha.visible = False
            etiqueta.visible = False
            return

        vector = self.vec(componente_x, componente_y, 0) * escala
        inicio = origen + self.vec(0, 0, desfase_z)
        flecha.visible = True
        flecha.pos = inicio
        flecha.axis = vector

        etiqueta.visible = True
        etiqueta.text = texto
        etiqueta.pos = inicio + vector + self.vec(0, self._radio_cuerpo * 0.7, 0)

    # ------------------------------------------------------------------
    def configurar_camara(self, modo: str) -> None:
        """Coloca la cámara en una de las vistas predefinidas."""
        if modo not in MODOS_CAMARA:
            modo = "general"
        self._modo_camara = modo
        self._seguir = modo == "seguir"
        if self._seguir:
            return

        centro = self._centro
        extension = self._extension
        try:
            self.escena.up = self.vec(0, 1, 0)
        except Exception:  # pragma: no cover
            pass

        if modo == "general":
            posicion = centro + self.vec(-0.35 * extension, 0.5 * extension, 1.8 * extension)
        elif modo == "lateral":
            posicion = centro + self.vec(0, 0.1 * extension, 2.1 * extension)
        elif modo == "frontal":
            posicion = centro + self.vec(2.1 * extension, 0.1 * extension, 0.05 * extension)
        else:  # aérea
            posicion = centro + self.vec(0.001 * extension, 2.1 * extension, 0.35 * extension)
            try:
                self.escena.up = self.vec(0, 0, -1)
            except Exception:  # pragma: no cover
                pass

        self.escena.center = centro
        self.escena.camera.pos = posicion
        self.escena.camera.axis = centro - posicion

    # ------------------------------------------------------------------
    @property
    def url(self) -> str:
        """Dirección local que muestra la escena (si se puede determinar)."""
        modulo = sys.modules.get("vpython.no_notebook")
        if modulo is None:
            return ""
        for nombre in ("__HTTP_PORT", "_no_notebook__HTTP_PORT"):
            puerto = getattr(modulo, nombre, None)
            if isinstance(puerto, int):
                return f"http://localhost:{puerto}/"
        return ""

    def cerrar(self) -> None:
        """
        Detiene el servidor web interno de VPython al cerrar la aplicación.

        Se hace en un hilo aparte con tiempo límite porque ``stop_server``
        espera a que terminen sus hilos; si el navegador ya no responde, la
        ventana debe cerrarse igualmente.
        """
        modulo = sys.modules.get("vpython.no_notebook")
        if modulo is None:
            return

        def _detener() -> None:
            try:
                modulo.stop_server()
            except Exception:  # pragma: no cover - cerrando de todos modos
                pass

        hilo = threading.Thread(target=_detener, name="cierre-vpython", daemon=True)
        hilo.start()
        hilo.join(timeout=2.0)


# ---------------------------------------------------------------------------
# Fábrica
# ---------------------------------------------------------------------------
def crear_escenario(preferir_3d: bool = True) -> Escenario3DBase:
    """
    Crea la escena 3D real o, si no es posible, un escenario vacío.

    Nunca lanza excepciones: la interfaz siempre recibe un objeto válido y
    muestra el mensaje de error al usuario.
    """
    if not preferir_3d:
        return EscenarioSin3D(
            "Modo sin visualización 3D: la simulación, los resultados y las "
            "gráficas siguen funcionando normalmente."
        )
    try:
        return EscenarioFisica3D()
    except Entorno3DNoDisponible as error:
        return EscenarioSin3D(str(error))
    except Exception as error:  # pragma: no cover - protección adicional
        return EscenarioSin3D(f"No se pudo crear la escena 3D: {error}")
