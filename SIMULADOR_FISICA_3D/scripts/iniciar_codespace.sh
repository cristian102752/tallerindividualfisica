#!/usr/bin/env bash
# =============================================================================
#  iniciar_codespace.sh
#  Arranca el escritorio virtual y abre el simulador en un solo paso.
#
#  Uso (desde cualquier carpeta del repositorio):
#      bash SIMULADOR_FISICA_3D/scripts/iniciar_codespace.sh
#      bash SIMULADOR_FISICA_3D/scripts/iniciar_codespace.sh --fondo
#      bash SIMULADOR_FISICA_3D/scripts/iniciar_codespace.sh --demo
#
#  --fondo : deja el simulador corriendo en segundo plano y libera la
#            terminal (útil si se pulsa Ctrl+C por costumbre). Para cerrarlo
#            use el número de proceso (PID) que se muestra al final.
#  --demo  : ejecuta la demostración por consola (no necesita pantalla).
#
#  Recuerde abrir el puerto 6080 en la pestaña "PORTS" de VS Code para ver el
#  escritorio en el navegador (agregue /vnc.html si no se abre solo).
# =============================================================================
set -uo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROYECTO="$(cd "${AQUI}/.." && pwd)"
PYTHON="${PYTHON:-python}"
LOG_SIMULADOR="/tmp/simulador_codespace.log"

# Ruta escribible desde la carpeta actual (funciona desde la raíz o desde el proyecto)
rel() {
  python3 -c 'import os,sys; print(os.path.relpath(sys.argv[1], os.getcwd()).replace(os.sep, "/"))' "$1" 2>/dev/null \
    || printf '%s' "$1"
}

MODO_DEMO=0
MODO_FONDO=0
for argumento in "$@"; do
  case "${argumento}" in
    --demo)            MODO_DEMO=1 ;;
    --fondo|--background) MODO_FONDO=1 ;;
    -h|--help)
      sed -n '3,20p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,2\}//'
      exit 0
      ;;
    *) echo "Opción desconocida: ${argumento} (use --fondo, --demo o -h)" >&2; exit 2 ;;
  esac
done

# 1) Escritorio virtual (Xvfb + x11vnc + noVNC)
bash "${AQUI}/escritorio_codespace.sh" || exit 1

# 2) Ejecutar el simulador dentro de esa pantalla
export DISPLAY="${PANTALLA:-:1}"
cd "${PROYECTO}" || exit 1

if [ "${MODO_DEMO}" -eq 1 ]; then
  echo
  echo "==> Ejecutando la demostración por consola (no necesita pantalla)…"
  exec "${PYTHON}" main.py --demo
fi

if [ "${MODO_FONDO}" -eq 1 ]; then
  echo
  echo "==> Abriendo el simulador en el escritorio virtual (${DISPLAY}), en segundo plano…"
  nohup "${PYTHON}" main.py --sin-3d >"${LOG_SIMULADOR}" 2>&1 &
  PID=$!
  sleep 4
  if kill -0 "${PID}" 2>/dev/null; then
    echo
    echo "  Simulador abierto (PID ${PID}). Esta terminal queda libre."
    echo "  Ábralo en el navegador con el puerto 6080 (termine la dirección en /vnc.html)."
    echo "  Para cerrar la ventana:   kill ${PID}"
    echo "  Registro de la aplicación: ${LOG_SIMULADOR}"
    exit 0
  fi
  echo "  El simulador terminó al arrancar. Últimas líneas de ${LOG_SIMULADOR}:" >&2
  tail -n 20 "${LOG_SIMULADOR}" >&2 || true
  exit 1
fi

echo
echo "==> Abriendo el simulador en el escritorio virtual (${DISPLAY})…"
echo
echo "    IMPORTANTE: no pulse Ctrl+C aquí mientras use el simulador."
echo "    Esta terminal queda ocupada por la ventana; para cerrarla, cierre"
echo "    la ventana del simulador o pulse Ctrl+C al terminar."
echo "    Si prefiere que la terminal quede libre: use  --fondo"
echo
"${PYTHON}" main.py --sin-3d
CODIGO=$?

echo
echo "==> El simulador se cerró (código ${CODIGO})."
echo "    El escritorio virtual sigue activo. Para detenerlo:"
echo "    bash $(rel "${AQUI}/escritorio_codespace.sh") --detener"
exit "${CODIGO}"
