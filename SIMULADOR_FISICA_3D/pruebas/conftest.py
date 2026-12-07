"""
Configuración común de las pruebas.

Agrega la carpeta del proyecto al ``sys.path`` (para importar fisica,
graficas, experimentos) y fuerza el backend Agg de Matplotlib para que las
pruebas se puedan ejecutar sin pantalla.
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
