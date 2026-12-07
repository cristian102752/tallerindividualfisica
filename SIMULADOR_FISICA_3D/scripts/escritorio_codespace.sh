#!/usr/bin/env bash
# =============================================================================
#  escritorio_codespace.sh
#  Escritorio virtual en el navegador para ver la interfaz Tkinter del
#  simulador dentro de GitHub Codespaces (o cualquier Linux sin monitor).
#
#  Instala y arranca:   Xvfb (pantalla virtual) -> x11vnc (servidor VNC)
#                       -> noVNC + websockify (VNC dentro del navegador)
#
#  Uso:
#      bash scripts/escritorio_codespace.sh
#      export DISPLAY=:1
#      python main.py --sin-3d
#
#  Para detenerlo todo:
#      bash scripts/escritorio_codespace.sh --detener
# =============================================================================
set -uo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROYECTO="$(cd "${AQUI}/.." && pwd)"

# Ruta de un archivo tal como se escribe desde la carpeta actual, para que las
# instrucciones funcionen tanto desde la raíz del repositorio como desde
# SIMULADOR_FISICA_3D/.
rel() {
  python3 -c 'import os,sys; print(os.path.relpath(sys.argv[1], os.getcwd()).replace(os.sep, "/"))' "$1" 2>/dev/null \
    || printf '%s' "$1"
}

PUERTO_NOVNC="${PUERTO_NOVNC:-6080}"
PUERTO_VNC="${PUERTO_VNC:-5900}"
PANTALLA="${PANTALLA:-:1}"
GEOMETRIA="${GEOMETRIA:-1600x1000x24}"
WEB_NOVNC="${WEB_NOVNC:-/usr/share/novnc}"

if [ -t 1 ]; then
  AZUL="\033[1;36m"; ROJO="\033[1;31m"; VERDE="\033[1;32m"; NORMAL="\033[0m"
else
  AZUL=""; ROJO=""; VERDE=""; NORMAL=""
fi

info()  { printf "${AZUL}==>${NORMAL} %s\n" "$*"; }
ok()    { printf "${VERDE}OK ${NORMAL} %s\n" "$*"; }
error() { printf "${ROJO}ERROR:${NORMAL} %s\n" "$*" >&2; }

# ---------------------------------------------------------------------------
# Detener los servicios
# ---------------------------------------------------------------------------
detener() {
  info "Deteniendo escritorio virtual…"
  pkill -f "websockify.*${PUERTO_NOVNC}" 2>/dev/null || true
  pkill -f "x11vnc" 2>/dev/null || true
  pkill -f "Xvfb ${PANTALLA}" 2>/dev/null || true
  ok "Servicios detenidos."
  exit 0
}

if [ "${1:-}" = "--detener" ] || [ "${1:-}" = "--stop" ]; then
  detener
fi

# ---------------------------------------------------------------------------
# 1. Dependencias
# ---------------------------------------------------------------------------
faltan=0
for herramienta in Xvfb x11vnc websockify; do
  command -v "$herramienta" >/dev/null 2>&1 || faltan=1
done

if [ "$faltan" -eq 1 ]; then
  info "Instalando Xvfb, x11vnc, noVNC y websockify (sólo la primera vez)…"
  if ! command -v sudo >/dev/null 2>&1; then
    error "Se necesitan permisos de administrador para instalar los paquetes."
    exit 1
  fi
  sudo apt-get update -qq
  if ! sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
        xvfb x11vnc novnc websockify >/tmp/instalacion_escritorio.log 2>&1; then
    error "No se pudieron instalar los paquetes. Revise /tmp/instalacion_escritorio.log"
    error "Instálelos a mano con: sudo apt-get install -y xvfb x11vnc novnc websockify"
    exit 1
  fi
  ok "Paquetes instalados."
fi

if [ ! -d "$WEB_NOVNC" ]; then
  error "No se encontró la carpeta web de noVNC ($WEB_NOVNC)."
  error "Instálela con: sudo apt-get install -y novnc"
  exit 1
fi

# noVNC no incluye index.html: si se abre el puerto tal cual, el navegador
# muestra un listado de archivos en vez del escritorio. Se prepara una carpeta
# con enlaces a los archivos de noVNC y un index.html que salta a vnc.html
# conectándose automáticamente.
WEB_PROPIA="${WEB_PROPIA:-${HOME}/.cache/simulador_novnc}"

preparar_pagina_inicio() {
  mkdir -p "${WEB_PROPIA}" || return 1
  for elemento in "${WEB_NOVNC}"/*; do
    [ -e "${elemento}" ] || continue
    nombre="$(basename "${elemento}")"
    [ "${nombre}" = "index.html" ] && continue
    ln -sfn "${elemento}" "${WEB_PROPIA}/${nombre}"
  done
  rm -f "${WEB_PROPIA}/index.html"
  cat > "${WEB_PROPIA}/index.html" <<'HTML'
<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>Escritorio del simulador</title>
  <meta http-equiv="refresh" content="0; url=vnc.html?autoconnect=1&amp;resize=scale">
</head>
<body style="font-family:sans-serif;background:#0d1117;color:#e6edf3;padding:2rem">
  <p>Abriendo el escritorio del simulador…</p>
  <p>Si no se abre automáticamente, pulse
     <a style="color:#58a6ff" href="vnc.html?autoconnect=1&amp;resize=scale">aquí</a>.</p>
</body>
</html>
HTML
}

if ! preparar_pagina_inicio; then
  info "No se pudo crear la página de inicio; se usará la carpeta de noVNC."
  WEB_PROPIA="${WEB_NOVNC}"
fi

# ---------------------------------------------------------------------------
# 2. Pantalla virtual (Xvfb)
# ---------------------------------------------------------------------------
if pgrep -f "Xvfb ${PANTALLA}" >/dev/null 2>&1; then
  ok "La pantalla virtual ${PANTALLA} ya está activa."
else
  info "Creando pantalla virtual ${PANTALLA} (${GEOMETRIA})…"
  Xvfb "${PANTALLA}" -screen 0 "${GEOMETRIA}" -nolisten tcp >/tmp/xvfb.log 2>&1 &
  sleep 1
  if ! pgrep -f "Xvfb ${PANTALLA}" >/dev/null 2>&1; then
    error "No se pudo iniciar Xvfb. Revise /tmp/xvfb.log"
    exit 1
  fi
  ok "Pantalla virtual activa."
fi

# ---------------------------------------------------------------------------
# 3. Servidor VNC (x11vnc)
# ---------------------------------------------------------------------------
if pgrep -f "x11vnc" >/dev/null 2>&1; then
  ok "El servidor VNC ya está activo."
else
  info "Iniciando x11vnc en el puerto ${PUERTO_VNC}…"
  x11vnc -display "${PANTALLA}" -nopw -listen 0.0.0.0 -forever -shared \
         -rfbport "${PUERTO_VNC}" -quiet >/tmp/x11vnc.log 2>&1 &
  sleep 1
  if ! pgrep -f "x11vnc" >/dev/null 2>&1; then
    error "No se pudo iniciar x11vnc. Revise /tmp/x11vnc.log"
    exit 1
  fi
  ok "Servidor VNC activo."
fi

# ---------------------------------------------------------------------------
# 4. noVNC en el navegador (websockify)
# ---------------------------------------------------------------------------
lanzar_noVNC() {
  info "Publicando el escritorio en el puerto ${PUERTO_NOVNC} (noVNC)…"
  websockify --web="${WEB_PROPIA}" "${PUERTO_NOVNC}" "localhost:${PUERTO_VNC}" \
             >/tmp/websockify.log 2>&1 &
  sleep 1
  if ! pgrep -f "websockify.*${PUERTO_NOVNC}" >/dev/null 2>&1; then
    error "No se pudo iniciar websockify. Revise /tmp/websockify.log"
    exit 1
  fi
  ok "Escritorio publicado."
}

if pgrep -f "websockify.*${PUERTO_NOVNC}" >/dev/null 2>&1; then
  if pgrep -f "websockify.*--web=${WEB_PROPIA}" >/dev/null 2>&1; then
    ok "noVNC ya está activo en el puerto ${PUERTO_NOVNC}."
  else
    info "Reiniciando noVNC para que el puerto abra el escritorio directamente…"
    pkill -f "websockify.*${PUERTO_NOVNC}" 2>/dev/null || true
    sleep 1
    lanzar_noVNC
  fi
else
  lanzar_noVNC
fi

# ---------------------------------------------------------------------------
# 5. Instrucciones
# ---------------------------------------------------------------------------
# En Codespaces estas variables existen y permiten mostrar la URL exacta.
URL_INFO="     La dirección será similar a:
       https://<nombre-del-codespace>-${PUERTO_NOVNC}.app.github.dev"
if [ -n "${CODESPACE_NAME:-}" ] && [ -n "${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-}" ]; then
  URL_INFO="     Dirección de este codespace:
       https://${CODESPACE_NAME}-${PUERTO_NOVNC}.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN}"
fi

cat <<FIN

$(printf "${VERDE}")════════════════════════════════════════════════════════════════════$(printf "${NORMAL}")
  Escritorio virtual listo
$(printf "${VERDE}")════════════════════════════════════════════════════════════════════$(printf "${NORMAL}")

  1) En VS Code (Codespaces) abra la pestaña "PORTS" / "PUERTOS".
  2) Busque el puerto ${PUERTO_NOVNC} y pulse "Open in Browser"
     (si le pide visibilidad, elija "Public" o mantenga la sesión iniciada).
${URL_INFO}
     El puerto abre el escritorio directamente. Si en su lugar viera un
     listado de archivos ("Directory listing for /"), agregue al final:
       /vnc.html

  3) En esta misma terminal ejecute:

       export DISPLAY=${PANTALLA}
       python $(rel "${PROYECTO}/main.py") --sin-3d

     La ventana del simulador aparecerá dentro del escritorio del navegador.

  Nota: la escena 3D de VPython se muestra en OTRA pestaña del navegador y
  necesita acceso a localhost, por eso en Codespaces se usa --sin-3d.
  Los cálculos, el panel de resultados y todas las gráficas funcionan igual.

  Para detener el escritorio virtual:
       bash $(rel "${AQUI}/escritorio_codespace.sh") --detener

FIN
