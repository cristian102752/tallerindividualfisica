"""
Pruebas de las gráficas (sin pantalla, backend Agg).

Comprueban que las figuras se construyen, que contienen los paneles y las
etiquetas exigidas y que se pueden guardar como PNG e incrustar en la
interfaz con la clase ``GraficaTiempoReal``.
"""

from __future__ import annotations

import math

import pytest
from matplotlib.figure import Figure

import fisica as fis
import graficas as graf


def _resultado(**cambios) -> fis.ResultadoSimulacion:
    datos = dict(masa=2.0, velocidad_inicial=3.0, fuerza_aplicada=4.0,
                 gravedad=9.81, altura_inicial=10.0, tiempo_simulacion=5.0)
    datos.update(cambios)
    return fis.ModeloMovimiento(fis.ParametrosSimulacion(**datos)).simular()


def test_figura_de_simulacion_tiene_seis_paneles():
    figura = graf.crear_figura_simulacion(_resultado())
    assert isinstance(figura, Figure)
    assert len(figura.axes) == 6
    titulos = [eje.get_title() for eje in figura.axes]
    assert any("Posición horizontal" in t for t in titulos)
    assert any("Altura" in t for t in titulos)
    assert any("Velocidad horizontal" in t for t in titulos)
    assert any("Velocidad vertical" in t for t in titulos)
    assert any("Aceleración" in t for t in titulos)


def test_ejes_con_unidades_y_cuadricula():
    figura = graf.crear_figura_simulacion(_resultado())
    eje = figura.axes[0]
    assert "Tiempo" in eje.get_xlabel()
    assert "m" in eje.get_ylabel()
    assert eje.get_legend() is not None
    assert any(linea.get_visible() for linea in eje.get_xgridlines())


def test_figura_de_comparacion_superpone_experimentos():
    resultados = [_resultado(masa=2.0), _resultado(masa=10.0)]
    figura = graf.crear_figura_comparacion(resultados, ["Exp. 1", "Exp. 2"])
    assert isinstance(figura, Figure)
    assert len(figura.axes) == 4
    etiquetas = [linea.get_label() for eje in figura.axes for linea in eje.get_lines()]
    assert "Exp. 1" in etiquetas and "Exp. 2" in etiquetas


def test_comparacion_requiere_datos():
    with pytest.raises(ValueError):
        graf.crear_figura_comparacion([])


def test_figura_de_resumen_con_tiempo_infinito():
    """Con g = 0 el tiempo de caída es infinito: la gráfica no debe fallar."""
    resultados = [_resultado(), _resultado(gravedad=0.0, altura_inicial=5.0)]
    figura = graf.crear_figura_resumen(resultados, ["Con gravedad", "Sin gravedad"])
    assert len(figura.axes) == 3


def test_guardar_figura_crea_el_archivo(tmp_path):
    figura = graf.crear_figura_simulacion(_resultado())
    destino = tmp_path / "subcarpeta" / "simulacion.png"
    ruta = graf.guardar_figura(figura, destino)
    assert ruta.exists()
    assert ruta.stat().st_size > 1000


def test_grafica_en_tiempo_real_se_prepara_y_actualiza():
    grafica = graf.GraficaTiempoReal()
    resultado = _resultado()
    grafica.preparar(resultado)
    assert grafica.eje_y.get_xlim()[1] > 0

    grafica.actualizar(resultado.tiempo_total / 2)
    datos_y = grafica._punto_y.get_ydata()
    assert len(datos_y) == 1
    assert datos_y[0] >= 0.0

    grafica.actualizar(resultado.tiempo_total)
    assert grafica._punto_y.get_ydata()[0] == pytest.approx(0.0, abs=1e-6)


def test_grafica_en_tiempo_real_se_limpia():
    grafica = graf.GraficaTiempoReal()
    grafica.preparar(_resultado())
    grafica.limpiar()
    assert len(grafica._linea_y.get_xdata()) == 0
    assert grafica._resultado is None
    grafica.actualizar(1.0)  # no debe fallar sin datos


def test_grafica_en_tiempo_real_sin_caida():
    """Si el cuerpo no llega al suelo, la gráfica también debe funcionar."""
    grafica = graf.GraficaTiempoReal()
    resultado = _resultado(gravedad=0.0, altura_inicial=5.0)
    grafica.preparar(resultado)
    grafica.actualizar(resultado.tiempo_total)
    assert math.isfinite(grafica._punto_y.get_ydata()[0])
