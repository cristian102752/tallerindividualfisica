"""
main.py
=========================================================================
Punto de entrada del SIMULADOR 3D DE MOVIMIENTO Y CAÍDA LIBRE (SENA · ADSO).

Formas de uso:
    python main.py                 -> abre la interfaz gráfica completa
    python main.py --sin-3d        -> interfaz sin escena VPython (modo de reserva)
    python main.py --demo          -> ejecuta una demostración por consola,
                                      imprime los resultados y guarda las gráficas
    python main.py --demo --salida carpeta_destino

El programa está pensado para ejecutarse desde Visual Studio Code con
Windows, pero también funciona en Linux y macOS.
=========================================================================
"""

from __future__ import annotations

import argparse
import os
import sys
import traceback
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
if str(RAIZ) not in sys.path:  # permite ejecutar el archivo desde cualquier carpeta
    sys.path.insert(0, str(RAIZ))

VERSION = "1.0.0"
TITULO = "Simulador 3D de Física · Movimiento y Caída Libre"


def _pantallas_virtuales() -> list[str]:
    """Pistas sobre pantallas X ya activas (por ejemplo Xvfb en :1).

    Se leen los sockets de /tmp/.X11-unix: si el usuario ya arrancó el
    escritorio virtual pero olvidó ``export DISPLAY``, se le puede indicar
    exactamente qué número usar.
    """
    pantallas: list[str] = []
    try:
        for socket in sorted(Path("/tmp/.X11-unix").glob("X*")):
            sufijo = socket.name[1:]
            if sufijo.isdigit():
                pantallas.append(f":{sufijo}")
    except OSError:
        pass
    return pantallas

def _ruta_desde_aqui(destino: Path) -> str:
    """Devuelve `destino` como ruta ejecutable desde la carpeta actual.

    Sirve para que los mensajes de ayuda muestren comandos que funcionan
    tanto si el usuario está en la raíz del repositorio como dentro de
    SIMULADOR_FISICA_3D/.
    """
    try:
        relativa = os.path.relpath(destino, Path.cwd())
    except ValueError:  # unidades distintas (Windows): usar la ruta absoluta
        relativa = str(destino)
    return relativa.replace(os.sep, "/")

# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def _preparar_consola_windows() -> None:
    """Mejora la nitidez de la interfaz en pantallas con escalado de Windows."""
    if sys.platform != "win32":
        return
    try:  # pragma: no cover - sólo Windows
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def _linea(caracter: str = "=", largo: int = 78) -> str:
    return caracter * largo


# ---------------------------------------------------------------------------
# Modo demostración (sin ventanas): ideal para comprobar la física
# ---------------------------------------------------------------------------
def ejecutar_demo(carpeta_salida: str | None = None) -> int:
    """Ejecuta dos experimentos de ejemplo, valida las fórmulas y guarda gráficas."""
    import matplotlib

    matplotlib.use("Agg")  # sin ventana: sólo archivos PNG

    import experimentos as reg
    import fisica as fis
    import graficas as graf

    salida = Path(carpeta_salida) if carpeta_salida else RAIZ / "salidas"
    salida.mkdir(parents=True, exist_ok=True)

    print(_linea())
    print(f"  {TITULO}")
    print("  Demostración automática · SENA ADSO")
    print(_linea())

    casos = [
        ("Experimento 1", "experimento_1", dict(masa=2.0, velocidad_inicial=3.0, fuerza_aplicada=4.0,
                               gravedad=9.81, altura_inicial=10.0, tiempo_simulacion=10.0)),
        ("Experimento 2", "experimento_2", dict(masa=10.0, velocidad_inicial=3.0, fuerza_aplicada=4.0,
                               gravedad=9.81, altura_inicial=10.0, tiempo_simulacion=10.0)),
        ("Caída libre (2 kg, h=20 m)", "caida_libre", dict(masa=2.0, velocidad_inicial=0.0, fuerza_aplicada=0.0,
                                             gravedad=9.81, altura_inicial=20.0, tiempo_simulacion=10.0)),
    ]

    registro = reg.RegistroExperimentos(ruta=salida / "experimentos_demo.json", autoguardar=False)
    resultados = []
    etiquetas = []

    for nombre, clave_archivo, datos in casos:
        parametros = fis.ParametrosSimulacion(**datos).validado()
        modelo = fis.ModeloMovimiento(parametros)
        resultado = modelo.simular(muestras=1201)
        resultados.append(resultado)
        etiquetas.append(nombre)
        registro.agregar(parametros, resultado, nombre=nombre)

        print(f"\n{nombre}")
        print(_linea("-"))
        print(f"  Parámetros       : {parametros.describir()}")
        print(f"  Aceleración ax   : {modelo.aceleracion_horizontal:.4f} m/s²   (a + F/m)")
        print(f"  Tiempo de caída  : {modelo.tiempo_caida:.4f} s")
        print(f"  Duración simulada: {resultado.tiempo_total:.4f} s "
              f"({'llega al suelo' if resultado.llego_al_suelo else 'no llega al suelo'})")
        print(f"  Desplazamiento x : {resultado.desplazamiento_horizontal:.4f} m")
        print(f"  Velocidad final  : {resultado.velocidad_final:.4f} m/s   (resultante |v|)")
        print(f"  Velocidad vx/vy  : {resultado.velocidad_horizontal_final:.4f} / "
              f"{resultado.velocidad_vertical_final:.4f} m/s")
        print(f"  Velocidad impacto: {resultado.velocidad_impacto:.4f} m/s   (vertical)")
        print(f"  Energía final    : {resultado.energia_cinetica_final:.4f} J")
        print("  Primeras muestras (t, x, y, vx, vy):")
        for indice in range(0, len(resultado.tiempos), max(1, len(resultado.tiempos) // 5)):
            print(
                f"    t={resultado.tiempos[indice]:6.2f} s   "
                f"x={resultado.x[indice]:7.3f} m   "
                f"y={resultado.y[indice]:7.3f} m   "
                f"vx={resultado.vx[indice]:7.3f}   "
                f"vy={resultado.vy[indice]:8.3f} m/s"
            )

        figura = graf.crear_figura_simulacion(resultado, titulo=f"{nombre} · {resultado.formula_horizontal}")
        ruta = graf.guardar_figura(figura, salida / f"graficas_{clave_archivo}.png")
        try:
            destino_visible = ruta.relative_to(RAIZ)
        except ValueError:
            destino_visible = ruta
        print(f"  Gráficas guardadas en: {destino_visible}")

    # ------------------------- verificación matemática independiente
    print("\n" + _linea())
    print("  VERIFICACIÓN MATEMÁTICA (comprobación contra fórmulas escritas a mano)")
    print(_linea("-"))
    errores = 0
    for resultado, nombre in zip(resultados, etiquetas):
        p = resultado.parametros
        ax_manual = p.aceleracion_configurada + p.fuerza_aplicada / p.masa
        t_caida_manual = (p.velocidad_vertical_inicial
                          + (p.velocidad_vertical_inicial ** 2 + 2 * p.gravedad * p.altura_inicial) ** 0.5) / p.gravedad
        t = min(t_caida_manual, p.tiempo_simulacion)
        x_manual = p.posicion_inicial_x + p.velocidad_inicial * t + 0.5 * ax_manual * t * t
        vx_manual = p.velocidad_inicial + ax_manual * t
        vy_manual = p.velocidad_vertical_inicial - p.gravedad * t
        v_manual = (vx_manual ** 2 + vy_manual ** 2) ** 0.5
        ec_manual = 0.5 * p.masa * v_manual ** 2
        impacto_manual = abs(p.velocidad_vertical_inicial - p.gravedad * t_caida_manual)

        comprobaciones = [
            ("ax", ax_manual, resultado.aceleracion_horizontal),
            ("t caída", t_caida_manual, resultado.tiempo_caida),
            ("x final", x_manual, resultado.x[-1]),
            ("vx final", vx_manual, resultado.vx[-1]),
            ("vy final", vy_manual, resultado.vy[-1]),
            ("|v| final", v_manual, resultado.velocidad_final),
            ("Ec final", ec_manual, resultado.energia_cinetica_final),
            ("v impacto", impacto_manual, resultado.velocidad_impacto),
        ]
        print(f"\n  {nombre}")
        for etiqueta, esperado, obtenido in comprobaciones:
            diferencia = abs(esperado - obtenido)
            ok = diferencia < 1e-6
            errores += 0 if ok else 1
            print(
                f"    {etiqueta:10s} manual={esperado:10.5f}  programa={obtenido:10.5f}  "
                f"{'✔ correcto' if ok else '✘ ERROR'}"
            )

    # ------------------------- tabla comparativa
    print("\n" + _linea())
    print("  TABLA COMPARATIVA DE EXPERIMENTOS")
    print(_linea("-"))
    print(registro.tabla_texto())

    figura_comparacion = graf.crear_figura_comparacion(resultados, etiquetas)
    ruta_comp = graf.guardar_figura(figura_comparacion, salida / "comparacion_experimentos.png")
    figura_resumen = graf.crear_figura_resumen(resultados, etiquetas)
    ruta_res = graf.guardar_figura(figura_resumen, salida / "resumen_barras.png")
    registro.exportar_csv(salida / "experimentos_demo.csv")

    print("\n" + _linea())
    print(f"  Imágenes generadas en: {salida}")
    print(f"    - {ruta_comp.name}")
    print(f"    - {ruta_res.name}")
    print("    - experimentos_demo.csv")
    print(_linea())
    if errores:
        print(f"  RESULTADO: {errores} diferencia(s) encontradas. Revise el motor físico.")
        return 1
    print("  RESULTADO: todas las comprobaciones coinciden con las fórmulas. ✔")
    print(_linea())
    return 0


# ---------------------------------------------------------------------------
# Interfaz gráfica
# ---------------------------------------------------------------------------
def ejecutar_interfaz(preferir_3d: bool = True) -> int:
    """Abre la ventana principal y se asegura de cerrar todos los procesos."""
    try:
        import interfaz
    except Exception as error:  # pragma: no cover - depende del equipo
        print("No se pudo cargar la interfaz gráfica:", error)
        print("Sugerencia: ejecute 'python main.py --demo' para comprobar la física.")
        traceback.print_exc()
        return 1

    if not interfaz.TKINTER_DISPONIBLE:
        print(_linea())
        print("  No se encontró Tkinter en este equipo.")
        print("  · Windows/macOS: reinstale Python desde python.org (incluye Tkinter).")
        print("  · Linux/Debian:  sudo apt install python3-tk")
        print(f"  · Mientras tanto puede usar:  python {_ruta_desde_aqui(RAIZ / 'main.py')} --demo")
        print(_linea())
        return 1

    try:
        aplicacion = interfaz.crear_aplicacion(preferir_3d=preferir_3d)
    except Exception as error:  # por ejemplo: sin pantalla (Codespaces, SSH, servidor)
        pantallas = _pantallas_virtuales()
        print(_linea())
        print("  No se pudo abrir la ventana del simulador:")
        print(f"  {error}")
        print("")
        print("  Si está en GitHub Codespaces o en un servidor Linux sin escritorio,")
        print("  la ventana Tkinter necesita una pantalla. Tiene dos caminos:")
        print("")
        print("    1) Ver solo los resultados y las gráficas (no necesita pantalla):")
        print(f"         python {_ruta_desde_aqui(RAIZ / 'main.py')} --demo")
        print("")
        print("    2) Abrir el escritorio virtual en el navegador y luego la interfaz:")
        print(f"         bash {_ruta_desde_aqui(RAIZ / 'scripts' / 'escritorio_codespace.sh')}")
        print("         export DISPLAY=:1")
        print(f"         python {_ruta_desde_aqui(RAIZ / 'main.py')} --sin-3d")
        print("")
        print("       O todo de una vez (arranca el escritorio y la interfaz):")
        print(f"         bash {_ruta_desde_aqui(RAIZ / 'scripts' / 'iniciar_codespace.sh')}")
        print("")
        if pantallas:
            print(f"  Pantalla virtual detectada: {' '.join(pantallas)}")
            print("  Si el escritorio ya está en marcha, basta con:")
            print(f"         export DISPLAY={pantallas[0]}")
            print(f"         python {_ruta_desde_aqui(RAIZ / 'main.py')} --sin-3d")
            print("")
        print("  Recuerde abrir el puerto 6080 en la pestaña PORTS del editor.")
        print("  La dirección debe terminar en /vnc.html si no se abre sola.")
        print("  La escena 3D de VPython requiere un navegador con acceso a")
        print("  localhost; conviene ejecutarla en su computador (Windows).")
        print(_linea())
        return 1

    codigo = 0
    try:
        aplicacion.mainloop()
    except KeyboardInterrupt:  # pragma: no cover
        codigo = 0
    except Exception:  # pragma: no cover
        traceback.print_exc()
        codigo = 1
    finally:
        try:
            aplicacion.cerrar_aplicacion()
        except Exception:  # pragma: no cover
            pass
        # VPython mantiene hilos del servidor web abiertos; se cierra el
        # proceso explícitamente para que la ventana no quede colgada.
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(codigo)
    return codigo


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    analizador = argparse.ArgumentParser(
        prog="simulador_fisica_3d",
        description=(
            "Simulador 3D de movimiento de los cuerpos y caída libre. "
            "Proyecto académico del SENA (ADSO)."
        ),
    )
    analizador.add_argument("--demo", action="store_true",
                            help="ejecuta una demostración por consola y guarda gráficas PNG")
    analizador.add_argument("--sin-3d", action="store_true", dest="sin_3d",
                            help="abre la interfaz sin la escena VPython")
    analizador.add_argument("--salida", metavar="CARPETA", default=None,
                            help="carpeta donde guardar las imágenes del modo --demo")
    analizador.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    argumentos = analizador.parse_args(argv)

    _preparar_consola_windows()

    if argumentos.demo:
        return ejecutar_demo(argumentos.salida)
    return ejecutar_interfaz(preferir_3d=not argumentos.sin_3d)


if __name__ == "__main__":
    sys.exit(main())
