#!/usr/bin/env bash
# =============================================================================
#  estado_escritorio.sh
#  Muestra en una sola pantalla el estado del escritorio virtual del
#  simulador en Codespaces: pantalla X, VNC, noVNC y la aplicación.
#
#  Uso:  bash scripts/estado_escritorio.sh
# =============================================================================
set -uo pipefail

PANTALLA="${PANTALLA:-:1}"
PUERTO_NOVNC="${PUERTO_NOVNC:-6080}"
PUERTO_VNC="${PUERTO_VNC:-5900}"

if [ -t 1 ]; then
  VERDE="\033[1;32m"; ROJO="\033[1;31m"; AMARILLO="\033[1;33m"; AZUL="\033[1;36m"; NORMAL="\033[0m"
else
  VERDE=""; ROJO=""; AMARILLO=""; AZUL=""; NORMAL=""
fi

estado() {  # estado <activo:0|1> <texto>
  if [ "$1" -eq 0 ]; then printf "${VERDE}  ACTIVO ${NORMAL} %s\n" "$2"
  else printf "${ROJO}  DETENIDO${NORMAL} %s\n" "$2"; fi
}

echo
printf "${AZUL}════════════════════════════════════════════════════════════════════${NORMAL}\n"
echo "  Estado del escritorio virtual del simulador"
printf "${AZUL}════════════════════════════════════════════════════════════════════${NORMAL}\n"

# 1) Pantalla virtual
pgrep -f "Xvfb ${PANTALLA}" >/dev/null 2>&1
estado $? "Pantalla virtual Xvfb ${PANTALLA} (sirve para abrir ventanas)"

# 2) Servidor VNC
pgrep -f "x11vnc.*${PUERTO_VNC}" >/dev/null 2>&1
estado $? "Servidor VNC x11vnc en el puerto ${PUERTO_VNC}"

# 3) noVNC / websockify
pgrep -f "websockify.*${PUERTO_NOVNC}" >/dev/null 2>&1
estado $? "noVNC (websockify) en el puerto ${PUERTO_NOVNC}"

if command -v curl >/dev/null 2>&1; then
  CODIGO_HTTP="$(curl -s -o /dev/null -m 3 -w '%{http_code}' "http://localhost:${PUERTO_NOVNC}/vnc.html" 2>/dev/null)"
  CODIGO_HTTP="${CODIGO_HTTP:-000}"
  if [ "${CODIGO_HTTP}" = "200" ]; then
    printf "${VERDE}  ACTIVO ${NORMAL} página vnc.html respondiendo (HTTP 200)\n"
  else
    printf "${AMARILLO}  AVISO  ${NORMAL} vnc.html respondió HTTP ${CODIGO_HTTP}\n"
  fi
fi

# 4) Aplicación
pgrep -f "main.py --sin-3d" >/dev/null 2>&1
ESTADO_APP=$?
estado ${ESTADO_APP} "Simulador (python main.py --sin-3d)"

# 5) Dirección para el navegador
echo
if [ -n "${CODESPACE_NAME:-}" ] && [ -n "${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-}" ]; then
  echo "  Abra esta dirección en el navegador:"
  echo "    https://${CODESPACE_NAME}-${PUERTO_NOVNC}.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN}/vnc.html"
else
  echo "  Abra el puerto ${PUERTO_NOVNC} en la pestaña PORTS y agregue /vnc.html al final."
fi

if [ "${ESTADO_APP}" -ne 0 ]; then
  echo
  echo "  El simulador no está abierto. Para abrirlo:"
  echo "    bash scripts/iniciar_codespace.sh --fondo"
fi

echo
printf "${AZUL}════════════════════════════════════════════════════════════════════${NORMAL}\n"
echo "  Registro de la aplicación: /tmp/simulador_codespace.log"
echo "  Detener el escritorio:     bash scripts/escritorio_codespace.sh --detener"
echo
