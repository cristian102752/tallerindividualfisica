"""
experimentos.py
=========================================================================
Registro y comparación de experimentos.

Cada vez que termina una simulación se guarda un ``Experimento`` con sus
parámetros y su resumen numérico. Con ese historial el estudiante puede:

    * ver la tabla comparativa (experimento, masa, v₀, F, a, t caída, x, v final);
    * comparar las gráficas de dos o más experimentos;
    * exportar los resultados a CSV para el informe;
    * conservar el historial entre sesiones (archivo JSON en ``datos/``).

El módulo no depende de Tkinter ni de Matplotlib: es lógica pura + archivos.
=========================================================================
"""

from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Sequence

from fisica import ModeloMovimiento, ParametrosSimulacion, ResultadoSimulacion

__all__ = [
    "Experimento",
    "RegistroExperimentos",
    "RUTA_HISTORIAL",
    "COLUMNAS_TABLA",
    "resultado_de",
]

# Carpeta de datos del proyecto (se crea automáticamente)
RUTA_HISTORIAL = Path(__file__).resolve().parent / "datos" / "experimentos.json"

# Columnas de la tabla comparativa exigida en la actividad
COLUMNAS_TABLA: list[tuple[str, str]] = [
    ("numero", "Exp."),
    ("masa", "Masa (kg)"),
    ("velocidad_inicial", "v₀ (m/s)"),
    ("fuerza_aplicada", "F (N)"),
    ("aceleracion_horizontal", "a (m/s²)"),
    ("tiempo_caida", "t caída (s)"),
    ("desplazamiento_horizontal", "Desplaz. x (m)"),
    ("velocidad_final", "v final (m/s)"),
]

CAMPOS_NUMERICOS = (
    "masa",
    "velocidad_inicial",
    "fuerza_aplicada",
    "aceleracion_configurada",
    "aceleracion_horizontal",
    "gravedad",
    "altura_inicial",
    "tiempo_caida",
    "tiempo_simulado",
    "desplazamiento_horizontal",
    "velocidad_final",
    "velocidad_horizontal_final",
    "velocidad_vertical_final",
    "velocidad_impacto",
    "altura_maxima",
    "energia_cinetica_final",
    "energia_cinetica_maxima",
)


def resultado_de(experimento: "Experimento", muestras: int = 1201) -> ResultadoSimulacion:
    """
    Recalcula la trayectoria completa de un experimento guardado.

    El historial sólo almacena parámetros y resumen; las curvas se obtienen
    aquí, aplicando exactamente el mismo motor físico. Así el archivo JSON
    se mantiene pequeño y siempre coherente con las fórmulas.
    """
    return ModeloMovimiento(experimento.parametros).simular(muestras=muestras)


def _numero_seguro(valor: Any) -> float:
    """Convierte a float finito; ``inf``/``NaN`` se sustituyen por 0 para JSON."""
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return 0.0
    return numero if math.isfinite(numero) else 0.0


# ---------------------------------------------------------------------------
# Experimento individual
# ---------------------------------------------------------------------------
@dataclass
class Experimento:
    """Una simulación guardada con sus parámetros y sus resultados."""

    numero: int
    parametros: ParametrosSimulacion
    resumen: dict[str, float]
    fecha: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    nombre: str = ""

    # ------------------------------ etiquetas ----------------------------
    @property
    def etiqueta(self) -> str:
        """Nombre corto para leyendas y tablas."""
        return self.nombre or f"Exp. {self.numero}"

    @property
    def etiqueta_larga(self) -> str:
        """Etiqueta descriptiva con los parámetros clave (para leyendas)."""
        p = self.parametros
        return (
            f"Exp. {self.numero}: m={p.masa:g} kg, v₀={p.velocidad_inicial:g} m/s, "
            f"F={p.fuerza_aplicada:g} N, h₀={p.altura_inicial:g} m"
        )

    # ------------------------------ tabla --------------------------------
    def fila_tabla(self) -> list[str]:
        """Valores formateados en el mismo orden que ``COLUMNAS_TABLA``."""
        datos = {
            "numero": str(self.numero),
            "masa": f"{self.parametros.masa:.2f}",
            "velocidad_inicial": f"{self.parametros.velocidad_inicial:.2f}",
            "fuerza_aplicada": f"{self.parametros.fuerza_aplicada:.2f}",
            "aceleracion_horizontal": f"{self.resumen.get('aceleracion_horizontal', 0.0):.3f}",
            "tiempo_caida": self._formatear_tiempo(self.resumen.get("tiempo_caida", 0.0)),
            "desplazamiento_horizontal": f"{self.resumen.get('desplazamiento_horizontal', 0.0):.2f}",
            "velocidad_final": f"{self.resumen.get('velocidad_final', 0.0):.2f}",
        }
        return [datos[clave] for clave, _ in COLUMNAS_TABLA]

    @staticmethod
    def _formatear_tiempo(valor: float) -> str:
        if not math.isfinite(valor):
            return "no cae"
        return f"{valor:.3f}"

    # --------------------------- serialización ---------------------------
    def a_diccionario(self) -> dict[str, Any]:
        return {
            "numero": self.numero,
            "nombre": self.nombre,
            "fecha": self.fecha,
            "parametros": self.parametros.a_diccionario(),
            "resumen": {clave: _numero_seguro(valor) for clave, valor in self.resumen.items()},
        }

    @classmethod
    def desde_diccionario(cls, datos: dict[str, Any]) -> "Experimento":
        parametros_dict = datos.get("parametros", {})
        # Sólo se pasan las claves conocidas (tolerante a archivos antiguos)
        permitidas = set(ParametrosSimulacion.ETIQUETAS)
        parametros = ParametrosSimulacion(
            **{k: float(v) for k, v in parametros_dict.items() if k in permitidas}
        )
        resumen = {k: _numero_seguro(v) for k, v in datos.get("resumen", {}).items()}
        return cls(
            numero=int(datos.get("numero", 0)),
            parametros=parametros,
            resumen=resumen,
            fecha=str(datos.get("fecha", "")),
            nombre=str(datos.get("nombre", "")),
        )

    def __str__(self) -> str:  # pragma: no cover - sólo depuración
        return self.etiqueta_larga


# ---------------------------------------------------------------------------
# Registro (historial) de experimentos
# ---------------------------------------------------------------------------
class RegistroExperimentos:
    """
    Lista de experimentos con guardado automático en disco.

    El archivo se guarda de forma "tolerante a fallos": si no se puede
    escribir (permisos, disco lleno) el programa sigue funcionando y sólo
    informa del problema, nunca se cierra inesperadamente.
    """

    def __init__(self, ruta: str | Path | None = None, autoguardar: bool = True):
        self.ruta = Path(ruta) if ruta is not None else RUTA_HISTORIAL
        self.autoguardar = autoguardar
        self._experimentos: list[Experimento] = []
        self.ultimo_error: str | None = None

    # ------------------------------ lectura ------------------------------
    def __len__(self) -> int:
        return len(self._experimentos)

    def __iter__(self) -> Iterable[Experimento]:
        return iter(self._experimentos)

    def __getitem__(self, indice: int) -> Experimento:
        return self._experimentos[indice]

    @property
    def experimentos(self) -> list[Experimento]:
        return list(self._experimentos)

    def esta_vacio(self) -> bool:
        return not self._experimentos

    def obtener(self, numero: int) -> Experimento | None:
        for experimento in self._experimentos:
            if experimento.numero == numero:
                return experimento
        return None

    def por_numeros(self, numeros: Sequence[int]) -> list[Experimento]:
        seleccionados = [self.obtener(n) for n in numeros]
        return [e for e in seleccionados if e is not None]

    # ------------------------------ escritura ----------------------------
    def agregar(
        self,
        parametros: ParametrosSimulacion,
        resultado: ResultadoSimulacion,
        nombre: str = "",
    ) -> Experimento:
        """Guarda un experimento y devuelve el registro creado."""
        numero = max((e.numero for e in self._experimentos), default=0) + 1
        experimento = Experimento(
            numero=numero,
            parametros=parametros,
            resumen=resultado.resumen(),
            nombre=nombre,
        )
        self._experimentos.append(experimento)
        if self.autoguardar:
            self.guardar()
        return experimento

    def eliminar(self, numero: int) -> bool:
        antes = len(self._experimentos)
        self._experimentos = [e for e in self._experimentos if e.numero != numero]
        cambio = len(self._experimentos) != antes
        if cambio and self.autoguardar:
            self.guardar()
        return cambio

    def limpiar(self) -> None:
        """Borra el historial (en memoria y en disco)."""
        self._experimentos.clear()
        if self.autoguardar:
            self.guardar()

    # ------------------------------ tabla --------------------------------
    def filas_tabla(self) -> list[tuple[str, list[str]]]:
        """Filas listas para un ``ttk.Treeview``: (id, valores)."""
        return [(str(e.numero), e.fila_tabla()) for e in self._experimentos]

    def resumen_comparativo(self) -> list[dict[str, float]]:
        """Datos numéricos de todos los experimentos (para análisis)."""
        return [dict(e.resumen, numero=e.numero) for e in self._experimentos]

    # --------------------------- persistencia ---------------------------
    def guardar(self, ruta: str | Path | None = None) -> bool:
        """Escribe el historial en JSON. Devuelve False si algo falla."""
        destino = Path(ruta) if ruta is not None else self.ruta
        try:
            destino.parent.mkdir(parents=True, exist_ok=True)
            contenido = {
                "aplicacion": "Simulador 3D de física - SENA ADSO",
                "version": 1,
                "guardado": datetime.now().isoformat(timespec="seconds"),
                "experimentos": [e.a_diccionario() for e in self._experimentos],
            }
            temporal = destino.with_suffix(".tmp")
            temporal.write_text(json.dumps(contenido, indent=2, ensure_ascii=False), encoding="utf-8")
            temporal.replace(destino)  # escritura atómica: evita archivos a medias
            self.ultimo_error = None
            return True
        except Exception as error:  # pragma: no cover - depende del sistema
            self.ultimo_error = f"No se pudo guardar el historial: {error}"
            return False

    def cargar(self, ruta: str | Path | None = None) -> int:
        """Lee el historial desde JSON. Devuelve cuántos experimentos cargó."""
        origen = Path(ruta) if ruta is not None else self.ruta
        if not origen.exists():
            self._experimentos = []
            return 0
        try:
            datos = json.loads(origen.read_text(encoding="utf-8"))
            lista = datos.get("experimentos", []) if isinstance(datos, dict) else datos
            self._experimentos = [Experimento.desde_diccionario(d) for d in lista if isinstance(d, dict)]
            self._experimentos.sort(key=lambda e: e.numero)
            self.ultimo_error = None
            return len(self._experimentos)
        except Exception as error:  # pragma: no cover - depende del sistema
            self._experimentos = []
            self.ultimo_error = f"No se pudo leer el historial ({error}). Se inicia vacío."
            return 0

    # ------------------------------ exportación -------------------------
    def exportar_csv(self, ruta: str | Path | None = None) -> Path:
        """Exporta el historial completo a CSV (compatible con Excel)."""
        destino = Path(ruta) if ruta is not None else self.ruta.with_suffix(".csv")
        destino.parent.mkdir(parents=True, exist_ok=True)
        encabezado = [titulo for _, titulo in COLUMNAS_TABLA] + [
            "Fecha",
            "Gravedad (m/s²)",
            "Altura inicial (m)",
            "Velocidad de impacto (m/s)",
            "Energía cinética final (J)",
        ]
        with destino.open("w", newline="", encoding="utf-8-sig") as archivo:
            escritor = csv.writer(archivo, delimiter=";")
            escritor.writerow(encabezado)
            for experimento in self._experimentos:
                escritor.writerow(
                    experimento.fila_tabla()
                    + [
                        experimento.fecha,
                        f"{experimento.parametros.gravedad:.2f}",
                        f"{experimento.parametros.altura_inicial:.2f}",
                        f"{experimento.resumen.get('velocidad_impacto', 0.0):.2f}",
                        f"{experimento.resumen.get('energia_cinetica_final', 0.0):.2f}",
                    ]
                )
        return destino

    # ------------------------------ informes ----------------------------
    def tabla_texto(self) -> str:
        """Tabla en texto plano (para la consola y el informe escrito)."""
        titulos = [titulo for _, titulo in COLUMNAS_TABLA]
        filas = [e.fila_tabla() for e in self._experimentos]
        anchos = [
            max(len(titulos[i]), *(len(fila[i]) for fila in filas)) if filas else len(titulos[i])
            for i in range(len(titulos))
        ]
        linea = "  ".join(titulo.ljust(anchos[i]) for i, titulo in enumerate(titulos))
        separador = "  ".join("-" * ancho for ancho in anchos)
        cuerpo = [
            "  ".join(valor.ljust(anchos[i]) for i, valor in enumerate(fila))
            for fila in filas
        ]
        return "\n".join([linea, separador, *cuerpo]) if cuerpo else "\n".join([linea, separador])
