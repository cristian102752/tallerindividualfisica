#!/usr/bin/env bash
# =============================================================================
#  iniciar_codespace.sh
#  Arranca el escritorio virtual y abre el simulador en un solo paso.
#
#  Uso (desde cualquier carpeta del repositorio):
#      bash SIMULADOR_FISICA_3D/scripts/iniciar_codespace.sh
#      bash SIMULADOR_FISICA_3D/scripts/iniciar_codespace.sh --demo
#
#  Recuerde abrir el puerto 6080 en la pestaña "PORTS" de VS Code para ver el
#  escritorio en el navegador.
# =============================================================================
set -uo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROYECTO="$(cd "${AQUI}/.." && pwd)"
PYTHON="${PYTHON:-python}"

# 1) Escritorio virtual (Xvfb + x11vnc + noVNC)
bash "${AQUI}/escritorio_codespace.sh" || exit 1

# 2) Ejecutar el simulador dentro de esa pantalla
export DISPLAY="${PANTALLA:-:1}"
cd "${PROYECTO}" || exit 1

if [ "${1:-}" = "--demo" ]; then
  echo
  echo "==> Ejecutando la demostración por consola (no necesita pantalla)…"
  exec "${PYTHON}" main.py --demo
fi

echo
echo "==> Abriendo el simulador en el escritorio virtual (${DISPLAY})…"
exec "${PYTHON}" main.py --sin-3d
