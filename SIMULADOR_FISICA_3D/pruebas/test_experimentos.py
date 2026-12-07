"""
Pruebas del historial de experimentos: numeración, tabla, persistencia,
exportación a CSV y recálculo de trayectorias.
"""

from __future__ import annotations

import json

import pytest

import experimentos as reg
import fisica as fis


def _experimento(masa: float = 2.0, fuerza: float = 4.0) -> tuple[fis.ParametrosSimulacion, fis.ResultadoSimulacion]:
    parametros = fis.ParametrosSimulacion(masa=masa, fuerza_aplicada=fuerza, altura_inicial=10.0)
    resultado = fis.ModeloMovimiento(parametros).simular()
    return parametros, resultado


def test_numeracion_consecutiva(tmp_path):
    registro = reg.RegistroExperimentos(ruta=tmp_path / "historial.json", autoguardar=False)
    assert len(registro) == 0
    primero = registro.agregar(*_experimento(2.0))
    segundo = registro.agregar(*_experimento(10.0))
    assert (primero.numero, segundo.numero) == (1, 2)
    assert len(registro) == 2


def test_columnas_de_la_tabla(tmp_path):
    registro = reg.RegistroExperimentos(ruta=tmp_path / "h.json", autoguardar=False)
    registro.agregar(*_experimento())
    claves = [clave for clave, _ in reg.COLUMNAS_TABLA]
    assert claves == [
        "numero", "masa", "velocidad_inicial", "fuerza_aplicada",
        "aceleracion_horizontal", "tiempo_caida",
        "desplazamiento_horizontal", "velocidad_final",
    ]
    fila = registro[0].fila_tabla()
    assert len(fila) == len(claves)
    assert fila[0] == "1"
    assert fila[1] == "2.00"          # masa
    assert fila[3] == "4.00"          # fuerza


def test_tabla_texto_incluye_encabezado(tmp_path):
    registro = reg.RegistroExperimentos(ruta=tmp_path / "h.json", autoguardar=False)
    registro.agregar(*_experimento())
    texto = registro.tabla_texto()
    assert "Masa (kg)" in texto
    assert "t caída (s)" in texto


def test_guardar_y_cargar_conserva_los_datos(tmp_path):
    ruta = tmp_path / "datos" / "historial.json"
    original = reg.RegistroExperimentos(ruta=ruta)
    parametros, resultado = _experimento(3.5, 7.0)
    original.agregar(parametros, resultado, nombre="Prueba")
    assert ruta.exists()

    copia = reg.RegistroExperimentos(ruta=ruta)
    cargados = copia.cargar()
    assert cargados == 1
    assert copia[0].parametros.masa == pytest.approx(3.5)
    assert copia[0].parametros.fuerza_aplicada == pytest.approx(7.0)
    assert copia[0].resumen["desplazamiento_horizontal"] == pytest.approx(
        resultado.desplazamiento_horizontal, rel=1e-9)
    assert copia[0].nombre == "Prueba"


def test_archivo_json_tiene_estructura_legible(tmp_path):
    ruta = tmp_path / "h.json"
    registro = reg.RegistroExperimentos(ruta=ruta)
    registro.agregar(*_experimento())
    contenido = json.loads(ruta.read_text(encoding="utf-8"))
    assert contenido["aplicacion"].startswith("Simulador")
    assert isinstance(contenido["experimentos"], list)
    assert contenido["experimentos"][0]["parametros"]["masa"] == pytest.approx(2.0)


def test_archivo_corrupto_no_rompe_el_programa(tmp_path):
    ruta = tmp_path / "h.json"
    ruta.write_text("{esto no es JSON", encoding="utf-8")
    registro = reg.RegistroExperimentos(ruta=ruta)
    assert registro.cargar() == 0
    assert len(registro) == 0
    assert registro.ultimo_error is not None


def test_limpiar_borra_todo(tmp_path):
    ruta = tmp_path / "h.json"
    registro = reg.RegistroExperimentos(ruta=ruta)
    registro.agregar(*_experimento())
    registro.limpiar()
    assert len(registro) == 0
    assert json.loads(ruta.read_text(encoding="utf-8"))["experimentos"] == []


def test_exportar_csv(tmp_path):
    ruta = tmp_path / "h.json"
    registro = reg.RegistroExperimentos(ruta=ruta, autoguardar=False)
    registro.agregar(*_experimento(2.0))
    registro.agregar(*_experimento(10.0))
    destino = registro.exportar_csv(tmp_path / "salida.csv")
    texto = destino.read_text(encoding="utf-8-sig")
    lineas = [linea for linea in texto.splitlines() if linea.strip()]
    assert len(lineas) == 3  # encabezado + 2 experimentos
    assert "Masa (kg)" in lineas[0]
    assert lineas[1].startswith("1;2.00")


def test_recuperar_por_numero(tmp_path):
    registro = reg.RegistroExperimentos(ruta=tmp_path / "h.json", autoguardar=False)
    registro.agregar(*_experimento(2.0))
    registro.agregar(*_experimento(10.0))
    assert registro.obtener(2).parametros.masa == pytest.approx(10.0)
    assert registro.obtener(99) is None
    assert len(registro.por_numeros([1, 99])) == 1


def test_eliminar_experimento(tmp_path):
    registro = reg.RegistroExperimentos(ruta=tmp_path / "h.json", autoguardar=False)
    registro.agregar(*_experimento())
    assert registro.eliminar(1) is True
    assert registro.eliminar(1) is False
    assert registro.esta_vacio()


def test_resultado_de_recalcula_la_trayectoria(tmp_path):
    registro = reg.RegistroExperimentos(ruta=tmp_path / "h.json", autoguardar=False)
    parametros, resultado = _experimento(2.0)
    experimento = registro.agregar(parametros, resultado)
    recalculado = reg.resultado_de(experimento)
    assert recalculado.tiempo_total == pytest.approx(resultado.tiempo_total)
    assert recalculado.desplazamiento_horizontal == pytest.approx(resultado.desplazamiento_horizontal)
    # El recálculo puede usar más muestras, pero debe describir la misma trayectoria.
    assert len(recalculado.tiempos) >= 601
    assert recalculado.x[-1] == pytest.approx(resultado.x[-1])


def test_etiquetas_de_experimento(tmp_path):
    registro = reg.RegistroExperimentos(ruta=tmp_path / "h.json", autoguardar=False)
    experimento = registro.agregar(*_experimento(2.0))
    assert experimento.etiqueta == "Exp. 1"
    assert "m=2 kg" in experimento.etiqueta_larga
