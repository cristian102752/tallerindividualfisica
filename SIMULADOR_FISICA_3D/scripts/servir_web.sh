#!/usr/bin/env bash
# =============================================================================
#  servir_web.sh
#  Publica la versión web del simulador (web/index.html) en un servidor local.
#
#  Uso (desde cualquier carpeta del repositorio):
#      bash SIMULADOR_FISICA_3D/scripts/servir_web.sh
#      PUERTO=8080 bash SIMULADOR_FISICA_3D/scripts/servir_web.sh
#
#  En Codespaces: abra el puerto indicado en la pestaña PORTS.
#  En Windows/Linux/Mac: abra http://localhost:<puerto> en el navegador.
# =============================================================================
set -uo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROYECTO="$(cd "${AQUI}/.." && pwd)"
WEB="${PROYECTO}/web"
PUERTO="${PUERTO:-8000}"
PYTHON="${PYTHON:-python}"

if [ ! -f "${WEB}/index.html" ]; then
  echo "ERROR: no se encontró ${WEB}/index.html" >&2
  exit 1
fi

if [ -n "${CODESPACE_NAME:-}" ] && [ -n "${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-}" ]; then
  URL="https://${CODESPACE_NAME}-${PUERTO}.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN}"
else
  URL="http://localhost:${PUERTO}"
fi

cat <<FIN

  Versión web del simulador
  -------------------------
  Servidor: puerto ${PUERTO}
  Dirección: ${URL}

  Abra esa dirección en el navegador (en Codespaces, pestaña PORTS).
  Para detener el servidor: Ctrl+C.

FIN

cd "${WEB}" || exit 1
exec "${PYTHON}" -m http.server "${PUERTO}" --bind 0.0.0.0
