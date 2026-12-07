# Cómo abrir y ejecutar el simulador en GitHub Codespaces

Esta guía explica cómo ejecutar el proyecto **en la nube, desde el navegador**,
usando GitHub Codespaces (VS Code en línea).

> **Importante:** Codespaces es un contenedor Linux **sin pantalla ni navegador**.
> Por eso allí funcionan el cálculo, el modo demostración, las gráficas y las
> pruebas automáticas; la **ventana Tkinter** requiere un escritorio virtual
> (se explica más abajo) y la **escena 3D de VPython** debe ejecutarse en tu
> computador (Windows), porque el navegador de tu equipo no puede alcanzar el
> `localhost` del contenedor.

---

## 1. Qué funciona en Codespaces

| Función | ¿Funciona en Codespaces? | Cómo |
|---|---|---|
| Cálculos, historial y comparación de experimentos | ✅ | `python main.py --demo` |
| Gráficas de Matplotlib (PNG) | ✅ | se generan en `salidas/` |
| Pruebas automáticas (51) | ✅ | `python -m pytest pruebas` |
| Ventana completa del simulador (Tkinter) | ⚠️ con escritorio virtual | `scripts/escritorio_codespace.sh` + `--sin-3d` |
| Escena 3D de VPython en el navegador | ❌ en Codespaces (✅ en Windows local) | ver sección 6 |

---

## 2. Crear el Codespace

1. Entra al repositorio en GitHub: `cristian102752/tallerindividualfisica`.
2. Pulsa el botón verde **`< > Code`** → pestaña **Codespaces** →
   **“Create codespace on …”**.
3. **Elige la rama correcta**: `arena/d3e43154-tallerindividualfisica`
   (ahí está el código; si ya se fusionó el Pull Request, elige `main`).
4. Espera a que se construya el contenedor. El `devcontainer` ya instala las
   dependencias (`numpy`, `matplotlib`, `vpython`, `pytest`).

Si prefieres hacerlo a mano, abre la terminal integrada (`` Ctrl + ` ``):

```bash
cd SIMULADOR_FISICA_3D
pip install -r requirements.txt
```

---

## 3. Opción A (la más rápida): resultados y gráficas

```bash
cd SIMULADOR_FISICA_3D
python main.py --demo
```

Verás en la terminal la tabla comparativa, la verificación matemática y la ruta
de las imágenes. Para verlas:

* abre la barra lateral **Explorer** → carpeta **`salidas/`**;
* haz clic en `graficas_experimento_1.png`, `comparacion_experimentos.png`,
  `resumen_barras.png` (se abren en el visor de VS Code);
* o usa **clic derecho → Download** para llevarlas al informe.

También puedes abrir la carpeta con **clic derecho → Open Preview** o usar el
comando `code salidas/graficas_experimento_1.png`.

---

## 4. Opción B: ejecutar las pruebas automáticas

```bash
cd SIMULADOR_FISICA_3D
python -m pytest pruebas -q
```

Resultado esperado: `51 passed`. (En la barra lateral **Testing** de VS Code
también aparecen las pruebas si activas pytest.)

---

## 5. Opción C: ver la interfaz completa con un escritorio virtual

Tkinter necesita una pantalla. En Codespaces se simula con **Xvfb + x11vnc +
noVNC**, que publica el escritorio en un puerto web.

> **Ruta rápida (todo en un comando):**
>
> ```bash
> bash SIMULADOR_FISICA_3D/scripts/iniciar_codespace.sh
> ```
>
> Luego abra el puerto **6080** en la pestaña *PORTS*. El script arranca el
> escritorio y lanza el simulador con `--sin-3d` en la pantalla virtual.
> Los pasos manuales son los de las secciones 5.1 a 5.3.
>
> Con **`--fondo`** la terminal queda libre (el simulador sigue abierto); al
> final muestra el número de proceso para cerrarlo:
>
> ```bash
> bash SIMULADOR_FISICA_3D/scripts/iniciar_codespace.sh --fondo
> # …para cerrar la ventana después:
> kill <PID>
> ```

### 5.1 Iniciar el escritorio

```bash
cd SIMULADOR_FISICA_3D
bash scripts/escritorio_codespace.sh
```

El script instala los paquetes la primera vez (1–2 minutos), arranca la pantalla
virtual y muestra las instrucciones.

### 5.2 Abrir el escritorio en el navegador

1. En VS Code abre la pestaña **PORTS / PUERTOS** (panel inferior).
2. Busca el puerto **6080** y pulsa **“Open in Browser”**
   (si pregunta por la visibilidad, deja “Privada” con tu sesión iniciada).
3. Se abre una pestaña con el escritorio vacío (noVNC).

El script deja una página de inicio que salta sola a `vnc.html` con
`autoconnect=1`, así que **la dirección del puerto abre el escritorio
directamente**.

> **Si ves «Directory listing for /»** (un listado con `app/`, `core/`,
> `vnc.html`…), es la carpeta de noVNC abierta sin página de inicio.
> Agrega `/vnc.html` al final de la dirección:
>
> ```
> https://<nombre-del-codespace>-6080.app.github.dev/vnc.html
> ```
>
> Con `git pull` y volviendo a ejecutar el script, la dirección sin
> `/vnc.html` también funciona. No necesitas reiniciar nada más: si noVNC
> ya estaba en marcha con la carpeta antigua, el script lo reinicia solo.

### 5.3 Lanzar el simulador dentro de ese escritorio

⚠️ **Ojo con la carpeta:** el programa está en `SIMULADOR_FISICA_3D/`. Si
ejecuta `python main.py` desde la raíz del repositorio, Python responde
`can't open file '/workspaces/.../main.py'`.

En la misma terminal:

```bash
cd SIMULADOR_FISICA_3D      # 1) entrar a la carpeta del proyecto
export DISPLAY=:1           # 2) usar la pantalla virtual
python main.py --sin-3d     # 3) abrir el simulador
```

> También puede ejecutar `python main.py --sin-3d` desde la raíz del
> repositorio: el `main.py` de la raíz es un lanzador que reenvía al programa
> real (funciona con `--demo`, `--sin-3d` y `-h`).

La ventana del simulador aparece dentro de la pestaña de noVNC. Puedes usar el
ratón y el teclado normalmente: cargar ejemplos, cambiar variables, simular,
pausar, ver las gráficas y comparar experimentos.

⚠️ **Mientras el simulador esté abierto, no pulses Ctrl+C en esa terminal**: la
ventana se cierra. La terminal queda ocupada por el programa (es normal). Si
prefieres que quede libre, usa `iniciar_codespace.sh --fondo`.

### 5.4 Comprobar que todo está en marcha

```bash
bash SIMULADOR_FISICA_3D/scripts/estado_escritorio.sh
```

Muestra en una sola pantalla si están activos Xvfb, x11vnc, noVNC y el
simulador, si `vnc.html` responde (HTTP 200) y la **dirección exacta** para
abrir el escritorio en el navegador.

> **Sugerencia:** si la ventana se ve pequeña, cambia el tamaño del navegador o
> reinicia el escritorio con otra resolución:
> `GEOMETRIA=1920x1080x24 bash scripts/escritorio_codespace.sh --detener` y
> vuelve a ejecutarlo.

### 5.4 Detener el escritorio

```bash
bash scripts/escritorio_codespace.sh --detener
```

---

## 5.5 Opción D (la más simple): versión web

`web/index.html` es la misma simulación escrita en un solo archivo HTML:
motor de cálculo, escena, panel, gráficas, historial y comparación. No necesita
pantalla virtual, ni VPython, ni instalar nada.

```bash
bash SIMULADOR_FISICA_3D/scripts/servir_web.sh
```

Abra el puerto **8000** en la pestaña *PORTS* (o la dirección que imprime el
script). Puede girar la escena arrastrando el ratón y usar todo sin VNC.

> Si prefiere descargar el archivo: clic derecho en `web/index.html` →
> *Download…* y ábralo con doble clic en su computador.

## 6. ¿Y la escena 3D?

VPython no dibuja en Python: crea un pequeño servidor web en el contenedor y el
navegador carga la escena desde `http://localhost:<puerto>`, conectándose por
WebSocket a otro puerto local. Ese `localhost` es el del **contenedor**, no el de
tu equipo, y Codespaces publica los puertos con dominios
`https://<codespace>-<puerto>.app.github.dev`, así que la conexión WebSocket no
se completa. Por eso:

* **En Codespaces** usa `--sin-3d`: se mantienen todos los cálculos, el panel de
  resultados, las gráficas y la comparación (todo lo evaluable del proyecto).
* **Para la entrega con escena 3D**, ejecútalo en tu computador:

```bat
git clone https://github.com/cristian102752/tallerindividualfisica.git
cd tallerindividualfisica
git checkout arena/d3e43154-tallerindividualfisica
cd SIMULADOR_FISICA_3D
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

* Alternativa avanzada: **VS Code de escritorio** conectado al Codespace
  (*Remote Explorer → Codespaces → Connect*). El reenvío de puertos lleva
  `localhost` a tu equipo y, en algunos equipos, la escena 3D logra conectarse.
  No está garantizado: VPython abre el navegador automáticamente, algo que no
  ocurre dentro del contenedor.

---

## 7. Comandos de referencia rápida

```bash
# Situarse en el proyecto
cd SIMULADOR_FISICA_3D

# Dependencias
pip install -r requirements.txt

# Demostración + imágenes en salidas/
python main.py --demo

# Pruebas
python -m pytest pruebas -q

# Escritorio remoto (noVNC en el puerto 6080)
bash scripts/escritorio_codespace.sh
export DISPLAY=:1
python main.py --sin-3d

# …o todo de una vez desde la raíz del repositorio:
bash SIMULADOR_FISICA_3D/scripts/iniciar_codespace.sh --fondo

# Versión web (un solo archivo, sin VNC):
bash SIMULADOR_FISICA_3D/scripts/servir_web.sh

# Comprobar el estado del escritorio y ver la dirección exacta:
bash SIMULADOR_FISICA_3D/scripts/estado_escritorio.sh

# Detener el escritorio
bash scripts/escritorio_codespace.sh --detener
```

---

## 8. Problemas frecuentes en Codespaces

| Síntoma | Causa | Solución |
|---|---|---|
| «Directory listing for /» en el puerto 6080 | Se abrió la carpeta de noVNC sin página de inicio | Agrega `/vnc.html` a la URL (o `git pull` y repite el script) |
| `can't open file '/workspaces/.../main.py'` | Está en la raíz del repositorio | `cd SIMULADOR_FISICA_3D` antes de `python main.py` (o use el `main.py` de la raíz) |
| `No module named tkinter` | La imagen no trae Tk | `sudo apt-get install -y python3-tk` y repite |
| `No se pudo abrir la ventana del simulador: no display name…` | No hay pantalla | Usa `--demo` o el escritorio virtual (sección 5) |
| El mensaje dice «Pantalla virtual detectada: :1» | El escritorio sí está activo, falta exportar `DISPLAY` | `export DISPLAY=:1` en esa misma terminal y repite `python main.py --sin-3d` |
| No quiero montar VNC | VNC solo hace falta para la ventana Tkinter | Use la versión web: `bash scripts/servir_web.sh` y abra el puerto 8000 |
| El puerto 6080 no aparece | El script no se ejecutó bien | Revisa `/tmp/xvfb.log`, `/tmp/x11vnc.log`, `/tmp/websockify.log` |
| La ventana se ve borrosa o cortada | Resolución del escritorio virtual | Ejecuta `GEOMETRIA=1920x1080x24 bash scripts/escritorio_codespace.sh` |
| El codespace se suspende | Inactividad | Vuelve a abrirlo desde github.com/codespaces; los archivos se conservan |
| `pip` se demora mucho | VPython instala dependencias de Jupyter | Es normal la primera vez (1–2 min) |
