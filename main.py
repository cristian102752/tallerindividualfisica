"""
main.py (lanzador de la raíz del repositorio)
=========================================================================
Permite ejecutar el simulador desde la carpeta principal del repositorio,
sin tener que entrar antes a ``SIMULADOR_FISICA_3D/``:

    python main.py                 -> interfaz completa
    python main.py --sin-3d        -> interfaz sin escena 3D
    python main.py --demo          -> demostración + gráficas PNG
    python main.py -h              -> ayuda

El programa real está en ``SIMULADOR_FISICA_3D/main.py``: este archivo sólo
lo localiza, agrega su carpeta al ``sys.path`` y lo ejecuta tal cual (los
argumentos y el código de salida se conservan).
=========================================================================
"""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
PROYECTO = RAIZ / "SIMULADOR_FISICA_3D"
PUNTO_DE_ENTRADA = PROYECTO / "main.py"


def main() -> int:
    if not PUNTO_DE_ENTRADA.exists():
        print("No se encontró SIMULADOR_FISICA_3D/main.py.")
        print(f"Revise que la carpeta del proyecto esté en: {PROYECTO}")
        return 1

    # La carpeta del proyecto debe estar en sys.path para que funcionen
    # los imports internos (fisica, graficas, interfaz, experimentos...).
    sys.path.insert(0, str(PROYECTO))

    try:
        runpy.run_path(str(PUNTO_DE_ENTRADA), run_name="__main__")
    except SystemExit as salida:  # el programa interno usa sys.exit(...)
        codigo = salida.code
        return codigo if isinstance(codigo, int) else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
