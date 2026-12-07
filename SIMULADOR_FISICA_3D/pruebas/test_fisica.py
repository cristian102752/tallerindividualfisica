"""
Pruebas del motor de cálculo físico.

Cada prueba compara el resultado del programa con el resultado de aplicar la
fórmula "a mano" (calculado con operaciones independientes), de modo que un
error en las ecuaciones haga fallar la prueba.
"""

from __future__ import annotations

import math

import pytest

import fisica as fis


# ---------------------------------------------------------------------------
# Segunda ley de Newton y aceleración horizontal
# ---------------------------------------------------------------------------
def test_aceleracion_por_fuerza():
    """F = m·a  =>  a = F/m. Con m=2 kg y F=4 N la aceleración es 2 m/s²."""
    modelo = fis.ModeloMovimiento(fis.ParametrosSimulacion(masa=2.0, fuerza_aplicada=4.0,
                                                          aceleracion_configurada=0.0))
    assert modelo.aceleracion_horizontal == pytest.approx(2.0)


def test_aceleracion_se_suma_a_la_configurada():
    """ax = a_configurada + F/m."""
    modelo = fis.ModeloMovimiento(fis.ParametrosSimulacion(
        masa=5.0, fuerza_aplicada=10.0, aceleracion_configurada=1.5))
    assert modelo.aceleracion_horizontal == pytest.approx(1.5 + 10.0 / 5.0)


def test_masa_grande_reduce_la_aceleracion():
    """Con la misma fuerza, más masa implica menos aceleración (2 kg vs 10 kg)."""
    ligero = fis.ModeloMovimiento(fis.ParametrosSimulacion(masa=2.0, fuerza_aplicada=4.0))
    pesado = fis.ModeloMovimiento(fis.ParametrosSimulacion(masa=10.0, fuerza_aplicada=4.0))
    assert ligero.aceleracion_horizontal == pytest.approx(2.0)
    assert pesado.aceleracion_horizontal == pytest.approx(0.4)
    assert pesado.aceleracion_horizontal < ligero.aceleracion_horizontal


def test_fuerza_equivalente():
    """F = m·ax con la aceleración total."""
    modelo = fis.ModeloMovimiento(fis.ParametrosSimulacion(
        masa=4.0, fuerza_aplicada=8.0, aceleracion_configurada=1.0))
    assert modelo.fuerza_equivalente == pytest.approx(4.0 * modelo.aceleracion_horizontal)
    assert modelo.fuerza_equivalente == pytest.approx(12.0)


# ---------------------------------------------------------------------------
# Movimiento horizontal y vertical
# ---------------------------------------------------------------------------
def test_posicion_y_velocidad_en_t_igual_1():
    """x = x0 + v0·t + ½·ax·t²,  vx = v0 + ax·t (t = 1 s)."""
    p = fis.ParametrosSimulacion(masa=2.0, velocidad_inicial=3.0, fuerza_aplicada=4.0,
                                 gravedad=9.81, altura_inicial=10.0, tiempo_simulacion=5.0,
                                 aceleracion_configurada=0.0, posicion_inicial_x=0.0)
    modelo = fis.ModeloMovimiento(p)
    muestra = modelo.evaluar(1.0)
    assert muestra.x == pytest.approx(3.0 * 1 + 0.5 * 2.0 * 1 ** 2)      # 4.0 m
    assert muestra.vx == pytest.approx(3.0 + 2.0 * 1)                    # 5.0 m/s
    assert muestra.y == pytest.approx(10.0 - 0.5 * 9.81 * 1 ** 2)        # 5.095 m
    assert muestra.vy == pytest.approx(-9.81 * 1.0)


def test_energia_cinetica_y_velocidad_resultante():
    """v = √(vx²+vy²)  y  Ec = ½·m·v²."""
    modelo = fis.ModeloMovimiento(fis.ParametrosSimulacion(
        masa=3.0, velocidad_inicial=2.0, gravedad=9.81, altura_inicial=50.0,
        tiempo_simulacion=10.0))
    muestra = modelo.evaluar(1.2)
    vx, vy, m = muestra.vx, muestra.vy, modelo.parametros.masa
    assert muestra.velocidad == pytest.approx(math.hypot(vx, vy))
    assert muestra.energia_cinetica == pytest.approx(0.5 * m * (vx ** 2 + vy ** 2))


def test_tiempo_de_caida_caida_libre():
    """t = √(2h/g): con h = 10 m y g = 9.81 m/s² son 1.4278 s."""
    modelo = fis.ModeloMovimiento(fis.ParametrosSimulacion(altura_inicial=10.0, gravedad=9.81))
    assert modelo.tiempo_caida == pytest.approx(math.sqrt(2 * 10.0 / 9.81))


def test_tiempo_de_caida_con_velocidad_vertical_inicial():
    """t = (vy0 + √(vy0²+2gh))/g al lanzar hacia arriba."""
    modelo = fis.ModeloMovimiento(fis.ParametrosSimulacion(
        altura_inicial=10.0, gravedad=9.81, velocidad_vertical_inicial=5.0))
    esperado = (5.0 + math.sqrt(25.0 + 2 * 9.81 * 10.0)) / 9.81
    assert modelo.tiempo_caida == pytest.approx(esperado)
    assert modelo.cae_al_suelo


def test_la_gravedad_no_cambia_el_tiempo_de_caida():
    """Dos masas distintas caen en el mismo tiempo (caída libre sin rozamiento)."""
    uno = fis.ModeloMovimiento(fis.ParametrosSimulacion(masa=2.0, altura_inicial=10.0))
    dos = fis.ModeloMovimiento(fis.ParametrosSimulacion(masa=10.0, altura_inicial=10.0))
    assert uno.tiempo_caida == pytest.approx(dos.tiempo_caida)


# ---------------------------------------------------------------------------
# Suelo, límites y casos especiales
# ---------------------------------------------------------------------------
def test_el_cuerpo_nunca_baja_del_suelo():
    """En ninguna muestra la altura puede ser negativa."""
    resultado = fis.ModeloMovimiento(fis.ParametrosSimulacion(
        altura_inicial=10.0, tiempo_simulacion=10.0)).simular()
    assert float(resultado.y.min()) >= 0.0
    assert resultado.y[-1] == pytest.approx(0.0)


def test_simulacion_termina_al_llegar_al_suelo():
    """La duración efectiva es la caída, aunque se pidan más segundos."""
    resultado = fis.ModeloMovimiento(fis.ParametrosSimulacion(
        altura_inicial=10.0, tiempo_simulacion=50.0)).simular()
    assert resultado.tiempo_total == pytest.approx(math.sqrt(2 * 10 / 9.81))
    assert resultado.llego_al_suelo is True


def test_simulacion_termina_al_agotarse_el_tiempo():
    """Si el tiempo es menor que la caída, no se llega al suelo."""
    modelo = fis.ModeloMovimiento(fis.ParametrosSimulacion(
        altura_inicial=100.0, tiempo_simulacion=2.0))
    resultado = modelo.simular()
    assert resultado.tiempo_total == pytest.approx(2.0)
    assert resultado.llego_al_suelo is False
    assert resultado.y[-1] > 0.0


def test_sin_gravedad_nunca_cae():
    """Con g = 0 la caída es infinita y el cuerpo mantiene su altura."""
    modelo = fis.ModeloMovimiento(fis.ParametrosSimulacion(
        gravedad=0.0, altura_inicial=5.0, tiempo_simulacion=3.0))
    assert math.isinf(modelo.tiempo_caida)
    assert modelo.cae_al_suelo is False
    assert modelo.evaluar(3.0).y == pytest.approx(5.0)


def test_altura_cero_no_divide_por_cero():
    """Con h0 = 0 el tiempo de caída es cero y no hay errores numéricos."""
    modelo = fis.ModeloMovimiento(fis.ParametrosSimulacion(altura_inicial=0.0))
    assert modelo.tiempo_caida == pytest.approx(0.0)
    muestra = modelo.evaluar(0.0)
    assert muestra.y == pytest.approx(0.0)
    resultado = modelo.simular()
    assert len(resultado.tiempos) >= 2


def test_velocidad_inicial_negativa():
    """Una velocidad inicial negativa desplaza el cuerpo hacia la izquierda."""
    resultado = fis.ModeloMovimiento(fis.ParametrosSimulacion(
        velocidad_inicial=-5.0, fuerza_aplicada=0.0, altura_inicial=10.0)).simular()
    assert resultado.desplazamiento_horizontal < 0
    assert resultado.x[-1] < 0


def test_velocidad_impacto_caida_libre():
    """v impacto = √(2gh) = 14.007 m/s para 10 m."""
    resultado = fis.ModeloMovimiento(fis.ParametrosSimulacion(
        altura_inicial=10.0, gravedad=9.81)).simular()
    assert resultado.velocidad_impacto == pytest.approx(math.sqrt(2 * 9.81 * 10.0))


def test_evaluar_recorta_tiempos_fuera_de_rango():
    """Un tiempo negativo o mayor que la duración se recorta al intervalo válido."""
    modelo = fis.ModeloMovimiento(fis.ParametrosSimulacion(altura_inicial=10.0, tiempo_simulacion=5.0))
    assert modelo.evaluar(-3.0).tiempo == pytest.approx(0.0)
    assert modelo.evaluar(99.0).tiempo == pytest.approx(modelo.tiempo_final)


# ---------------------------------------------------------------------------
# Validaciones
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("masa", [0.0, -1.0, -25.0])
def test_masa_no_positiva_es_invalida(masa):
    """La masa debe ser mayor que cero (evita divisiones entre cero)."""
    with pytest.raises(fis.ErrorValidacion) as info:
        fis.ModeloMovimiento(fis.ParametrosSimulacion(masa=masa))
    assert "mayor que cero" in str(info.value)


@pytest.mark.parametrize("campo,valor", [
    ("gravedad", -9.81),
    ("altura_inicial", -5.0),
    ("tiempo_simulacion", 0.0),
])
def test_parametros_fisicamente_invalidos(campo, valor):
    parametros = fis.ParametrosSimulacion(**{campo: valor})
    mensajes = " ".join(e["mensaje"] for e in parametros.validar())
    assert mensajes  # hay al menos un error
    with pytest.raises(fis.ErrorValidacion):
        parametros.validado()


def test_valor_no_numerico_es_invalido():
    parametros = fis.ParametrosSimulacion(masa=float("nan"))
    assert any("finito" in e["mensaje"] for e in parametros.validar())


def test_mensajes_de_error_en_espanol_y_con_unidades():
    errores = fis.ParametrosSimulacion(gravedad=-1.0).validar()
    assert errores
    assert errores[0]["campo"] == "Gravedad"
    assert "negativa" in errores[0]["mensaje"]


def test_no_hay_errores_duplicados():
    errores = fis.ParametrosSimulacion(masa=0.0).validar()
    campos = [e["campo"] for e in errores]
    assert campos.count("Masa") == 1


# ---------------------------------------------------------------------------
# Series temporales
# ---------------------------------------------------------------------------
def test_series_temporales_coherentes():
    resultado = fis.ModeloMovimiento(fis.ParametrosSimulacion(
        masa=2.0, velocidad_inicial=3.0, fuerza_aplicada=4.0,
        altura_inicial=10.0, tiempo_simulacion=5.0)).simular(muestras=501)
    assert len(resultado.tiempos) == 501
    assert resultado.tiempos[0] == pytest.approx(0.0)
    assert resultado.tiempos[-1] == pytest.approx(resultado.tiempo_total)
    assert resultado.x[0] == pytest.approx(0.0)
    assert resultado.y[0] == pytest.approx(10.0)
    assert resultado.vx[0] == pytest.approx(3.0)
    assert resultado.vy[0] == pytest.approx(0.0)
    # La energía cinética nunca es negativa
    assert float(resultado.energia_cinetica.min()) >= 0.0


def test_resumen_contiene_las_claves_de_la_tabla():
    resultado = fis.ModeloMovimiento(fis.ParametrosSimulacion()).simular()
    resumen = resultado.resumen()
    for clave in ("masa", "velocidad_inicial", "fuerza_aplicada", "aceleracion_horizontal",
                  "tiempo_caida", "desplazamiento_horizontal", "velocidad_final"):
        assert clave in resumen


def test_muestra_en_devuelve_un_instante_valido():
    resultado = fis.ModeloMovimiento(fis.ParametrosSimulacion(altura_inicial=10.0)).simular()
    muestra = resultado.muestra_en(resultado.tiempo_total / 2)
    assert 0.0 <= muestra.tiempo <= resultado.tiempo_total
    assert muestra.velocidad >= 0.0


def test_se_requieren_al_menos_dos_muestras():
    modelo = fis.ModeloMovimiento(fis.ParametrosSimulacion())
    with pytest.raises(ValueError):
        modelo.simular(muestras=1)
