#!/usr/bin/env bash
# =============================================================================
#  probar_web.sh
#  Ejecuta las pruebas de la versión web (física y lógica de la interfaz).
#
#  Uso:  bash scripts/probar_web.sh
#
#  Requiere Node.js (opcional). Si no está instalado, lo indica y termina bien:
#  el simulador funciona igual en el navegador.
# =============================================================================
set -uo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROYECTO="$(cd "${AQUI}/.." && pwd)"
PRUEBAS="${PROYECTO}/web/pruebas"

if ! command -v node >/dev/null 2>&1; then
  echo "Node.js no está instalado; las pruebas de la versión web son opcionales."
  echo "El simulador (web/index.html) funciona igual en el navegador."
  echo
  echo "Si quiere ejecutarlas, instale Node con:"
  echo "    sudo apt-get update && sudo apt-get install -y nodejs"
  exit 0
fi

if [ ! -d "${PRUEBAS}" ]; then
  echo "ERROR: no se encontró la carpeta ${PRUEBAS}" >&2
  exit 1
fi

fallo=0
for archivo in "${PRUEBAS}"/*.test.js; do
  [ -e "${archivo}" ] || continue
  echo
  echo "=== $(basename "${archivo}") ==="
  if ! node "${archivo}"; then
    fallo=1
  fi
done

echo
if [ "${fallo}" -eq 0 ]; then
  echo "Todas las pruebas de la versión web pasaron."
else
  echo "Algunas pruebas fallaron." >&2
fi
exit "${fallo}"
