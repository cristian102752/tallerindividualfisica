# SIMULADOR 3D DE FÍSICA — Movimiento de los cuerpos y caída libre

**Proyecto académico · SENA · Análisis y Desarrollo de Software (ADSO)**
Lenguaje: **Python** · 3D: **VPython** · Gráficas: **Matplotlib** · Cálculo: **NumPy** · Interfaz: **Tkinter**

---

## 1. Descripción

Este programa es un **simulador interactivo de física** que estudia el movimiento
de un cuerpo en dos dimensiones (horizontal y vertical) y la **caída libre**.

El usuario modifica siete variables físicas (masa, velocidad inicial, aceleración
configurada, fuerza aplicada, gravedad, tiempo y altura inicial), pulsa
**INICIAR SIMULACIÓN** y observa:

* una **esfera 3D** que se desplaza en un escenario con suelo cuadriculado, ejes
  X-Y-Z, trayectoria, sombra, línea de altura y flechas de **velocidad,
  aceleración, fuerza y gravedad**;
* un **panel de resultados en tiempo real** con tiempo, posición, velocidades,
  aceleración, fuerza, energía cinética y estado del cuerpo;
* **gráficas** (posición, altura, velocidades, aceleración y energía) que se
  actualizan durante y después de la simulación;
* una **tabla comparativa de experimentos** que permite contrastar dos o más
  condiciones físicas distintas (por ejemplo, la misma fuerza con 2 kg y con 10 kg).

> **Idea central:** el programa no “dibuja” el movimiento a ojo: cada fotograma
> se obtiene de las ecuaciones del movimiento uniformemente acelerado y de la
> caída libre. La animación sólo *consulta* al motor físico.

---

## 2. Objetivo general

Desarrollar un simulador 3D que permita **experimentar con variables físicas**,
**visualizar** el movimiento de un cuerpo, **calcular** posición y velocidad en
cada instante y **comparar** distintos experimentos, como apoyo al aprendizaje de
la cinemática en el programa ADSO.

### Objetivos específicos

1. Implementar correctamente las fórmulas de la segunda ley de Newton, el MRUA y
   la caída libre.
2. Representar el movimiento en un escenario tridimensional real (no una imagen
   estática) con vectores y trayectoria.
3. Ofrecer una interfaz organizada que permita modificar las variables y ver los
   resultados sin bloquearse.
4. Generar gráficas físicas correctas con títulos, unidades, cuadrícula y leyendas.
5. Guardar y comparar experimentos, manteniendo un historial entre sesiones.
6. Validar los datos de entrada y evitar errores numéricos (masa cero,
   divisiones por cero, alturas negativas, etc.).

---

## 3. Tecnologías utilizadas

| Tecnología | Uso en el proyecto |
|---|---|
| **Python 3.10+** | Lenguaje principal |
| **VPython** | Escena y animación 3D (se muestra en el navegador) |
| **Matplotlib** | Gráficas de la simulación y gráficas en tiempo real incrustadas en la ventana |
| **NumPy** | Cálculo vectorial de las trayectorias (series de tiempo) |
| **Tkinter / ttk** | Ventana, controles, panel de resultados, historial y tablas |
| **json / csv** | Persistencia del historial de experimentos |

> ¿Por qué VPython y no otra librería? Porque es la herramienta indicada para
> simulaciones físicas en 3D en Python: sus objetos (`sphere`, `arrow`, `box`,
> `curve`, `label`) representan magnitudes físicas de forma casi directa y se
> ejecutan en el navegador, sin necesidad de tarjeta gráfica especial.

---

## 4. Requisitos e instalación

### 4.1 Requisitos

* Windows 10/11 (también funciona en Linux o macOS).
* Python **3.10, 3.11 o 3.12** instalado desde <https://www.python.org/downloads/>
  (marque la casilla **“Add python.exe to PATH”** durante la instalación).
* Visual Studio Code con la extensión **Python**.
* Un navegador actualizado (Chrome, Edge o Firefox) para la escena 3D de VPython.
* Conexión a Internet sólo para instalar las librerías.

Compruebe la instalación abriendo una terminal:

```bat
python --version
pip --version
```

### 4.2 Instalación de dependencias

Desde la carpeta del proyecto (`SIMULADOR_FISICA_3D`):

```bat
:: 1) (recomendado) crear un entorno virtual
python -m venv .venv
.venv\Scripts\activate

:: 2) instalar las librerías
pip install --upgrade pip
pip install -r requirements.txt
```

En Linux/macOS los comandos equivalentes son:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> **Tkinter** viene incluido con Python en Windows. Si usa Linux y aparece el
> error `No module named tkinter`, instale el paquete del sistema:
> `sudo apt install python3-tk`.

---

## 5. Cómo ejecutar

Hay tres formas de usar el programa. Todas se pueden lanzar desde la terminal o
con **F5** en Visual Studio Code (hay configuraciones listas en `.vscode/launch.json`).

### 5.0 Versión web (la forma más fácil)

No requiere instalar Python ni librerías: **`web/index.html` contiene todo**
(motor físico, escena, panel de resultados, gráficas, historial y comparación).

- **Doble clic** en `SIMULADOR_FISICA_3D/web/index.html`, o
- servirla en el navegador (recomendado en Codespaces):

```bash
bash scripts/servir_web.sh          # http://localhost:8000
```

En GitHub Codespaces, abra el puerto **8000** en la pestaña *PORTS*. La escena
web es una representación en perspectiva dibujada en un canvas (se puede girar
arrastrando el ratón), por lo que funciona sin restricciones de red.

Además de la simulación completa, la página incluye una sección de
**caída comparada (objeto pesado vs objeto ligero)**: los dos objetos tienen el
mismo tamaño y solo cambia la masa, con y sin resistencia del aire. En el vacío
ambos tardan lo mismo; con aire el liviano alcanza menor velocidad límite
(`v_lim = √(mg/k)`) y llega después. Esa parte se integra numéricamente
(Runge–Kutta 4) y se explica dentro de la propia página, en la sección de
fórmulas.

### 5.1 Interfaz completa (modo normal)

```bat
python main.py
```

1. Se abre la ventana del simulador.
2. VPython abre automáticamente **una pestaña del navegador** con la escena 3D
   (si no se abre, use el botón *“Abrir escena 3D en el navegador”*).
3. Deje esa pestaña visible mientras simula.

### 5.2 Interfaz sin escena 3D (modo de reserva)

```bat
python main.py --sin-3d
```

Útil si el navegador está bloqueado o VPython no está instalado: el cálculo, el
panel de resultados y las gráficas funcionan igual.

### 5.3 Demostración por consola (sin ventanas)

```bat
python main.py --demo
```

Ejecuta tres experimentos, imprime los resultados, **verifica las fórmulas**
contra un cálculo hecho a mano y guarda las imágenes en `salidas/`:

* `graficas_experimento_1.png`, `graficas_experimento_2.png`, `graficas_caida_libre.png`
* `comparacion_experimentos.png`, `resumen_barras.png`
* `experimentos_demo.csv`

### 5.4 Pruebas automáticas (opcional)

```bat
pip install pytest
python -m pytest pruebas -v
```

### 5.5 Ejecutar en GitHub Codespaces (desde el navegador)

El repositorio incluye `.devcontainer/` y un script de escritorio remoto, así que
también se puede trabajar en la nube:

```bash
cd SIMULADOR_FISICA_3D
pip install -r requirements.txt      # el devcontainer ya lo hace al crear el codespace
python main.py --demo               # resultados + imágenes en salidas/
python -m pytest pruebas -q         # 51 pruebas

# Opción rápida: escritorio virtual (puerto 6080) + simulador en un solo paso
bash scripts/iniciar_codespace.sh

# …o paso a paso
bash scripts/escritorio_codespace.sh   # escritorio en el puerto 6080 (/vnc.html)
export DISPLAY=:1
python main.py --sin-3d                # interfaz completa dentro del navegador
```

> El programa está en `SIMULADOR_FISICA_3D/`. Desde la raíz del repositorio
> también funciona `python main.py` (lanzador que reenvía al programa real).

> La **escena 3D de VPython** necesita un navegador con acceso a `localhost` del
> equipo donde corre Python; en Codespaces el contenedor no tiene navegador, por
> eso allí se usa `--sin-3d` (todos los cálculos, el panel y las gráficas siguen
> funcionando). Para la entrega con 3D, ejecute el programa en Windows.

Guía detallada: [`documentacion/CODESPACES.md`](documentacion/CODESPACES.md).

---

## 6. Estructura del proyecto y responsabilidad de cada archivo

```
SIMULADOR_FISICA_3D/
│
├── main.py                 Punto de entrada: interfaz, modo --demo, --sin-3d
├── fisica.py               Motor de cálculo y validaciones (sin gráficos)
├── simulacion_3d.py        Escena 3D con VPython (esfera, ejes, vectores...)
├── graficas.py             Figuras de Matplotlib (completas, comparación y en vivo)
├── interfaz.py             Ventana Tkinter, controles, paneles, animación
├── experimentos.py         Historial de experimentos, persistencia JSON/CSV
├── requirements.txt        Dependencias
├── README.md               Este documento
│
├── web/
│   └── index.html          Versión web completa (un solo archivo, sin instalación)
│
├── scripts/
│   ├── servir_web.sh               Publica web/index.html con python -m http.server
│   ├── escritorio_codespace.sh     Escritorio virtual (Xvfb + noVNC) para Codespaces
│   ├── iniciar_codespace.sh        Escritorio + simulador de escritorio en un paso
│   └── estado_escritorio.sh        Diagnóstico del escritorio virtual
│
├── pruebas/                Pruebas automáticas (pytest)
│   ├── conftest.py
│   ├── test_fisica.py
│   ├── test_experimentos.py
│   └── test_graficas.py
│
├── documentacion/
│   ├── GUIA_PRESENTACION.md    Explicación sencilla para el instructor
│   ├── PRUEBAS_Y_VALIDACION.md Cálculos manuales y verificación de requisitos
│   ├── CODESPACES.md           Guía para ejecutarlo en GitHub Codespaces
│   └── capturas/               Imágenes de ejemplo generadas por el programa
│
├── datos/                  (se crea sola) historial experimentos.json / .csv
└── salidas/                (se crea sola) imágenes del modo --demo
```

| Archivo | Responsabilidad | Por qué está separado |
|---|---|---|
| `fisica.py` | Ecuaciones, validaciones, resultado con series de tiempo | Se puede probar sin interfaz ni gráficos; garantiza que la animación no “invente” física |
| `simulacion_3d.py` | Construir y actualizar la escena VPython | Si VPython no está disponible, devuelve un escenario vacío y el resto sigue funcionando |
| `graficas.py` | Crear objetos `Figure` de Matplotlib | No importa Tkinter: sirve para la ventana, para informes y para pruebas sin pantalla |
| `interfaz.py` | Organizar controles, botones, panel de resultados, historial, animación | Concentra la interacción del usuario y no contiene fórmulas físicas |
| `experimentos.py` | Guardar, cargar, exportar y comparar experimentos | Persistencia independiente de la interfaz |
| `main.py` | Arrancar la aplicación y ofrecer el modo demostración | Un único punto de entrada, fácil de ejecutar en VS Code |
| `web/index.html` | La misma simulación en el navegador: motor físico en JavaScript, escena, panel, gráficas, historial y comparación | Un solo archivo sin dependencias: se abre con doble clic, en Codespaces o en cualquier navegador |

### Flujo de datos

```
 Parámetros (Tkinter)
        │
        ▼
 ModeloMovimiento (fisica.py) ──► MuestraInstante(t) ──► Escena 3D (simulacion_3d.py)
        │                                   │
        │                                   └──────────► Panel de resultados (interfaz.py)
        ▼
 ResultadoSimulacion (series) ──► Gráficas (graficas.py) ──► Ventanas / PNG
        │
        └──────────► Historial y comparación (experimentos.py)
```

---

## 7. Variables físicas configurables

| # | Variable | Unidad | Rango del control | Qué hace |
|---|---|---|---|---|
| 1 | **Masa** | kg | 0.01 – 100 | Debe ser **> 0**. A mayor masa, menor aceleración para la misma fuerza. |
| 2 | **Velocidad inicial** (`v₀`) | m/s | −30 – 60 | Velocidad horizontal inicial. Admite negativos y cero. |
| 3 | **Aceleración configurada** (`a`) | m/s² | −15 – 15 | Aceleración horizontal adicional, independiente de la fuerza. |
| 4 | **Fuerza aplicada** (`F`) | N | −100 – 100 | Se convierte en aceleración mediante `a = F/m`. |
| 5 | **Gravedad** (`g`) | m/s² | 0 – 30 | Aceleración gravitatoria (9.81 por defecto). Con 0 no hay caída. |
| 6 | **Tiempo de simulación** | s | 0.1 – 20 | Duración máxima; la simulación termina antes si el cuerpo toca el suelo. |
| 7 | **Altura inicial** (`h₀`) | m | 0 – 60 | Altura de partida del movimiento vertical. |

**Opciones avanzadas** (por defecto en 0): *velocidad vertical inicial* (`vy₀`) y
*posición inicial X* (`x₀`). También hay un control de **velocidad de
reproducción** (0.1× – 3×) y un selector de **vista de cámara**.

---

## 8. Fórmulas físicas utilizadas

### 8.1 Leyes y ecuaciones

| Magnitud | Fórmula | Significado |
|---|---|---|
| Segunda ley de Newton | `F = m · a` | La fuerza neta produce una aceleración inversamente proporcional a la masa |
| Aceleración por la fuerza | `a = F / m` | Aceleración que aporta la fuerza aplicada |
| Aceleración horizontal total | `ax = a_configurada + F / m` | Suma de la aceleración configurada y la de la fuerza |
| Posición horizontal | `x(t) = x₀ + v₀·t + ½·ax·t²` | MRUA en el eje X |
| Velocidad horizontal | `vx(t) = v₀ + ax·t` | Cambia linealmente con el tiempo |
| Posición vertical | `y(t) = h₀ + vy₀·t − ½·g·t²` | Caída libre (con `vy₀ = 0` por defecto) |
| Velocidad vertical | `vy(t) = vy₀ − g·t` | Negativa porque apunta hacia abajo |
| Tiempo de caída | `t = (vy₀ + √(vy₀² + 2·g·h₀)) / g` | Solución de `y(t) = 0` (equivale a `√(2h/g)` cuando `vy₀ = 0`) |
| Velocidad resultante | `v = √(vx² + vy²)` | Módulo del vector velocidad |
| Energía cinética | `Ec = ½·m·v²` | Energía de movimiento del cuerpo |
| Fuerza equivalente | `F = m · ax` | Fuerza total que produciría la aceleración horizontal |

### 8.2 Ejemplo resuelto (Experimento 1)

Datos: `m = 2 kg`, `v₀ = 3 m/s`, `a_configurada = 0`, `F = 4 N`, `g = 9.81 m/s²`, `h₀ = 10 m`.

```
ax  = 0 + 4/2                       = 2.000 m/s²
t   = √(2 · 10 / 9.81)              = 1.4278 s
x   = 0 + 3·1.4278 + ½·2·1.4278²    = 6.3223 m
vx  = 3 + 2·1.4278                  = 5.8557 m/s
vy  = 0 − 9.81·1.4278               = −14.0071 m/s   (velocidad de impacto)
v   = √(5.8557² + 14.0071²)         = 15.1819 m/s
Ec  = ½ · 2 · 15.1819²              = 230.4891 J
```

El programa produce exactamente estos valores (ver
`documentacion/PRUEBAS_Y_VALIDACION.md`).

### 8.3 El cuerpo no atraviesa el suelo

La simulación **termina** cuando `y(t)` llega a 0 o cuando se agota el tiempo
configurado, lo que ocurra primero. La altura se limita a `y ≥ 0` y, si la
simulación continuara después del impacto, la velocidad vertical se anula
mientras el movimiento horizontal seguiría (el cuerpo “se detiene” al chocar).

---

## 9. Controles de la simulación

| Botón | Tecla | Qué hace |
|---|---|---|
| **Iniciar simulación** | F5 | Valida los datos, calcula la trayectoria y comienza la animación |
| **Pausar** | Espacio | Congela la animación conservando los valores |
| **Reanudar** | Espacio | Continúa desde el instante en que se pausó |
| **Reiniciar** | F6 | Vuelve el cuerpo a la posición inicial y los valores a cero |
| **Limpiar trayectoria** | — | Borra el trazo 3D sin mover el cuerpo |

La animación se ejecuta con `after()` de Tkinter a ~60 fotogramas por segundo:
**la ventana nunca se bloquea**, por eso los botones responden mientras la esfera
se mueve.

---

## 10. Panel de resultados en tiempo real

* Tiempo transcurrido (s)
* Posición horizontal `x` (m)
* Altura actual `y` (m)
* Velocidad horizontal `vx` (m/s)
* Velocidad vertical `vy` (m/s)
* Velocidad resultante `|v|` (m/s) → `√(vx²+vy²)`
* Aceleración horizontal `ax` (m/s²) → `a + F/m`
* Aceleración gravitatoria `g` (m/s²)
* Fuerza aplicada `F` (N)
* Energía cinética `Ec` (J) → `½mv²`
* **Estado del cuerpo:** *en movimiento*, *pausado* o *en reposo*

También se muestra el **cálculo aplicado** (`ax = a + F/m` con los números del
experimento) y un resumen final (tiempo de caída, v final, v de impacto, Ec final).

---

## 11. Sistema de gráficas

Con **“Ver las 6 gráficas”** (o **F7**) se abren, en una ventana con barra de
herramientas de Matplotlib:

1. Posición horizontal `x(t)` — m
2. Altura `y(t)` — m
3. Velocidad horizontal `vx(t)` — m/s
4. Velocidad vertical `vy(t)` — m/s
5. Aceleración `a(t)` — m/s²
6. Energía cinética `Ec(t)` — J

Todas incluyen título, nombres de ejes con unidades, cuadrícula, leyenda y una
línea punteada que marca el **instante de contacto con el suelo**. Se pueden
guardar como PNG para el informe.

Durante la simulación, la ventana principal muestra dos gráficas **en vivo**
(altura y posición) con la trayectoria completa como guía y un punto que avanza.

---

## 12. Comparación de experimentos

1. Al terminar cada simulación, el experimento se guarda automáticamente en el
   historial (si la casilla está marcada).
2. En la tabla inferior aparecen: **número, masa, v₀, F, aceleración, tiempo de
   caída, desplazamiento horizontal y velocidad final**.
3. Seleccione dos o más filas con **Ctrl + clic** y pulse **“Comparar
   seleccionados”** (o **F8**): se abre una ventana con la tabla y dos pestañas:
   * **Curvas comparadas:** x(t), y(t), vx(t) y |v|(t) superpuestas, una por experimento.
   * **Resumen en barras:** tiempo de caída, desplazamiento y velocidad final.
4. **“Exportar CSV”** genera un archivo compatible con Excel.
5. El historial se guarda en `datos/experimentos.json`, por lo que **se conserva
   entre sesiones** (hasta que se pulse “Borrar historial”).

### Ejemplo de comparación (Experimento 1 vs. Experimento 2)

| Exp. | Masa (kg) | v₀ (m/s) | F (N) | a (m/s²) | t caída (s) | Desplaz. (m) | v final (m/s) |
|---|---|---|---|---|---|---|---|
| 1 | 2.00 | 3.00 | 4.00 | 2.000 | 1.428 | 6.32 | 15.18 |
| 2 | 10.00 | 3.00 | 4.00 | 0.400 | 1.428 | 4.69 | 14.46 |

**Conclusión física:** la masa no cambia el tiempo de caída (1.428 s en ambos),
pero sí cambia la aceleración horizontal (`0.4` frente a `2.0 m/s²`) y por tanto
el desplazamiento: el cuerpo de 2 kg avanza 6.32 m y el de 10 kg sólo 4.69 m.

![Comparación de experimentos](documentacion/capturas/comparacion_experimentos.png)

---

## 13. Validaciones y estabilidad

* Todos los campos exigen **números finitos**; los mensajes de error indican el
  campo y la unidad.
* **Masa ≤ 0 se rechaza** con el mensaje *“debe ser mayor que cero”* (evita la
  división `F/m`).
* Gravedad negativa, altura negativa y tiempo ≤ 0 se rechazan con mensajes claros.
* Se controla el estado: no se puede pausar si no está en marcha, ni reanudar si
  no está pausada; los botones se habilitan y deshabilitan según el estado.
* Reiniciar restaura posición, vectores y gráficas; cada nueva simulación limpia
  las curvas anteriores pero conserva el historial.
* Si VPython no está instalado o el navegador no abre, la interfaz **no se
  bloquea**: sigue funcionando en modo de reserva y lo informa.
* El historial se escribe de forma atómica y tolera archivos dañados: si el JSON
  está corrupto, el programa arranca con un historial vacío y avisa.

---

## 14. Ejemplos de uso

### Ejemplo A — caída libre clásica

1. Pulse **“Caída libre vertical”** en los ejemplos.
2. **INICIAR**: la esfera baja desde 20 m sin desplazamiento horizontal.
3. Resultados esperados: `t = 2.019 s`, `v impacto = 19.81 m/s`, `Ec = 392.4 J`.

### Ejemplo B — influencia de la masa (actividad de comparación)

1. Cargue **“Experimento 1 (2 kg)”** → **INICIAR** → espere a que termine.
2. Cargue **“Experimento 2 (10 kg)”** → **INICIAR**.
3. En el historial seleccione las dos filas (Ctrl + clic) → **Comparar seleccionados**.
4. Observe en la tabla que el tiempo de caída es idéntico y el desplazamiento no.

### Ejemplo C — fuerza negativa (frenado)

1. Masa `2 kg`, `v₀ = 10 m/s`, fuerza `−6 N`, altura `0`, tiempo `3 s`.
2. La aceleración horizontal es `−3 m/s²`: el cuerpo frena, se detiene en
   `t = 3.33 s` (fuera del tiempo simulado) y retrocede si se amplía el tiempo.

### Ejemplo D — sin gravedad

1. Gravedad `0`.
2. El cuerpo no cae (tiempo de caída infinito) y sólo se mueve horizontalmente.
3. La gráfica de altura es una línea horizontal y la escena lo muestra con la
   flecha de gravedad oculta.

---

## 15. Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| `ModuleNotFoundError: No module named 'vpython'` | Dependencias no instaladas | `pip install -r requirements.txt` (con el entorno virtual activo) |
| La escena 3D no aparece | El navegador bloqueó `http://localhost` o hay otra pestaña abierta | Pulse *“Abrir escena 3D en el navegador”*, permita ventanas emergentes y recargue la pestaña |
| La escena 3D muestra “iniciando…” mucho tiempo | El navegador no se conectó | Espere o use `python main.py --sin-3d`; el simulador funciona igual |
| `No module named tkinter` (Linux) | Falta el paquete del sistema | `sudo apt install python3-tk` |
| `No se pudo abrir la ventana… no display name` | Entorno sin escritorio (Codespaces, SSH) | `python main.py --demo` o `bash scripts/escritorio_codespace.sh` + `--sin-3d` |
| `python` no se reconoce en Windows | Python no está en el PATH | Reinstale Python marcando “Add python.exe to PATH” o use `py main.py` |
| La ventana se ve cortada | Resolución pequeña | La ventana es redimensionable; también puede usar `--sin-3d` |
| Las gráficas tardan en abrir | Equipo lento | Es normal la primera vez (Matplotlib carga sus fuentes) |

---

## 16. Guía breve para presentar el proyecto al instructor

> **1. ¿Qué problema resuelve?**
> Muchas veces la caída libre y el movimiento acelerado se explican sólo con
> fórmulas en el tablero. Este programa permite *ver* el fenómeno en 3D, cambiar
> las variables y comprobar cómo cambia el movimiento, y además deja evidencia
> numérica y gráfica de cada experimento.
>
> **2. ¿Cómo funciona la simulación?**
> El usuario ajusta siete variables. Al pulsar INICIAR, el programa calcula la
> trayectoria completa (con NumPy) y luego la reproduce fotograma a fotograma en
> la escena 3D; cada fotograma pregunta al motor físico “¿dónde está el cuerpo en
> el instante t?”. Al llegar al suelo o al tiempo límite, se detiene y guarda el
> experimento.
>
> **3. ¿Qué variables se pueden modificar?**
> Masa, velocidad inicial, aceleración configurada, fuerza aplicada, gravedad,
> tiempo de simulación y altura inicial (más dos opcionales: velocidad vertical
> inicial y posición inicial X).
>
> **4. ¿Qué fórmulas se utilizan?**
> `F = m·a` (segunda ley de Newton), `ax = a + F/m`, `x = x₀ + v₀t + ½axt²`,
> `vx = v₀ + axt`, `y = h₀ + vy₀t − ½gt²`, `vy = vy₀ − gt`, `v = √(vx²+vy²)` y
> `Ec = ½mv²`.
>
> **5. ¿Cómo se calculan la posición y la velocidad?**
> Con esas ecuaciones evaluadas en cada instante `t`. La altura se limita a cero
> para que el cuerpo no atraviese el suelo y la simulación termina al impactar.
> La velocidad resultante y la energía se obtienen de `vx` y `vy`.
>
> **6. ¿Cómo se comparan los experimentos?**
> Cada simulación se guarda en un historial (JSON). El usuario selecciona dos o
> más filas y el programa muestra una tabla con masa, v₀, F, aceleración, tiempo
> de caída, desplazamiento y velocidad final, además de las curvas superpuestas.
> Así se ve, por ejemplo, que al aumentar la masa disminuye la aceleración y el
> desplazamiento, pero **no** el tiempo de caída.

La versión extendida (con preguntas frecuentes y guion de 5 minutos) está en
[`documentacion/GUIA_PRESENTACION.md`](documentacion/GUIA_PRESENTACION.md).

---

## 17. Evidencias de funcionamiento

Las imágenes de `documentacion/capturas/` fueron generadas por el propio programa
con `python main.py --demo`.

![Gráficas de una simulación](documentacion/capturas/graficas_experimento_1.png)

---

## 18. Autoría y contexto académico

* **Programa de formación:** Análisis y Desarrollo de Software (ADSO)
* **Centro:** SENA
* **Actividad:** Simulador 3D de movimiento de los cuerpos y caída libre
* **Año:** 2026

Este proyecto es material educativo: puede copiarse, modificarse y usarse en
clase citando su origen.
