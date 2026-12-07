# Pruebas y validación del simulador

Este documento reúne la **evidencia de funcionamiento** del programa: los
cálculos hechos a mano comparados con los del simulador, los casos límite
probados y la lista de verificación de los requisitos de la actividad.

---

## 1. Entorno de pruebas

| Elemento | Versión usada |
|---|---|
| Python | 3.11.2 |
| NumPy | 2.4.6 |
| Matplotlib | 3.11.2 |
| VPython | 7.6.5 |
| pytest | 8.x |

Comandos ejecutados:

```bash
python main.py --demo          # demostración + verificación matemática
python -m pytest pruebas -v    # 51 pruebas automáticas
```

---

## 2. Verificación con cálculo manual

### 2.1 Experimento 1 — masa 2 kg, v₀ = 3 m/s, F = 4 N, g = 9.81 m/s², h₀ = 10 m

Cálculo hecho a mano:

```
ax = 0 + 4/2                        = 2.00000 m/s²
t  = √(2·10/9.81)                   = 1.42784 s
x  = 3·1.42784 + ½·2·1.42784²       = 6.32227 m
vx = 3 + 2·1.42784                  = 5.85569 m/s
vy = −9.81·1.42784                  = −14.00714 m/s
|v|= √(5.85569² + 14.00714²)        = 15.18186 m/s
Ec = ½·2·15.18186²                  = 230.48907 J
```

Resultado del programa (`python main.py --demo`):

| Magnitud | Manual | Programa | Diferencia |
|---|---|---|---|
| Aceleración ax | 2.00000 | 2.00000 | 0.00000 ✔ |
| Tiempo de caída | 1.42784 | 1.42784 | 0.00000 ✔ |
| Posición final x | 6.32227 | 6.32227 | 0.00000 ✔ |
| Velocidad vx final | 5.85569 | 5.85569 | 0.00000 ✔ |
| Velocidad vy final | −14.00714 | −14.00714 | 0.00000 ✔ |
| Velocidad final \|v\| | 15.18186 | 15.18186 | 0.00000 ✔ |
| Energía cinética | 230.48907 | 230.48907 | 0.00000 ✔ |
| Velocidad de impacto | 14.00714 | 14.00714 | 0.00000 ✔ |

### 2.2 Experimento 2 — la misma fuerza con 10 kg

```
ax = 0 + 4/10                       = 0.40000 m/s²
t  = √(2·10/9.81)                   = 1.42784 s     ← igual que el Experimento 1
x  = 3·1.42784 + ½·0.4·1.42784²     = 4.69128 m
vx = 3 + 0.4·1.42784                = 3.57114 m/s
vy = −14.00714 m/s
|v|= 14.45521 m/s     Ec = 1044.76511 J
```

| Magnitud | Manual | Programa | Diferencia |
|---|---|---|---|
| Aceleración ax | 0.40000 | 0.40000 | 0.00000 ✔ |
| Tiempo de caída | 1.42784 | 1.42784 | 0.00000 ✔ |
| Posición final x | 4.69128 | 4.69128 | 0.00000 ✔ |
| Velocidad final \|v\| | 14.45521 | 14.45521 | 0.00000 ✔ |
| Energía cinética | 1044.76511 | 1044.76511 | 0.00000 ✔ |

**Lectura física:** al multiplicar la masa por 5, la aceleración horizontal se
divide por 5 (`2 → 0.4 m/s²`) y el desplazamiento baja de 6.32 m a 4.69 m, pero el
tiempo de caída no cambia (1.428 s en los dos casos).

### 2.3 Caída libre desde 20 m

```
t = √(2·20/9.81) = 2.01928 s
v impacto = 9.81 · 2.01928 = 19.80909 m/s
Ec = ½·2·19.80909² = 392.40000 J
```

Coincide exactamente con el programa (verificado por `--demo`).

### 2.4 Punto intermedio (t = 1 s, Experimento 1)

| Magnitud | Cálculo | Panel del programa |
|---|---|---|
| x | 3·1 + ½·2·1² = 4.000 m | 4.00 m ✔ |
| y | 10 − ½·9.81·1² = 5.095 m | 5.10 m ✔ |
| vx | 3 + 2·1 = 5.000 m/s | 5.00 m/s ✔ |
| vy | −9.81 m/s | −9.81 m/s ✔ |
| Ec | ½·2·(5² + 9.81²) = 121.236 J | 121.24 J ✔ |

---

## 3. Casos límite probados

| Caso | Entrada | Comportamiento esperado | Resultado |
|---|---|---|---|
| Masa nula | `m = 0` | Rechazo con mensaje “debe ser mayor que cero” | ✔ mensaje mostrado, no se simula |
| Masa negativa | `m = −3` | Rechazo | ✔ |
| Masa no numérica | `m = NaN` | Rechazo “debe ser un número finito” | ✔ |
| Gravedad negativa | `g = −9.81` | Rechazo | ✔ |
| Gravedad cero | `g = 0` | Nunca cae (`t = ∞`), altura constante | ✔ gráfica horizontal, sin errores |
| Altura cero | `h₀ = 0` | `t caída = 0`, sin división por cero | ✔ |
| Tiempo cero | `t = 0` | Rechazo del parámetro | ✔ |
| Tiempo menor que la caída | `h₀ = 100, t = 2` | Termina a los 2 s sin llegar al suelo | ✔ `llego_al_suelo = False` |
| Velocidad inicial negativa | `v₀ = −5` | Desplazamiento hacia la izquierda | ✔ `x` negativa |
| Lanzamiento hacia arriba | `vy₀ = 5, h₀ = 10` | `t = (5+√(25+196.2))/9.81 = 2.0258 s` | ✔ |
| Aceleración y fuerza negativas | `F = −200, m = 50` | `ax = −4 m/s²`, frena y retrocede | ✔ escena se reescala |
| Pausa sin simulación | Pulsar PAUSAR en reposo | Aviso, no cambia el estado | ✔ |
| Reanudar sin pausa | Pulsar REANUDAR en reposo | Aviso, no cambia el estado | ✔ |
| Historial dañado | JSON inválido | Arranca vacío y avisa | ✔ |
| Barrido de altura | `y(t) ≥ 0` en toda la serie | El cuerpo no atraviesa el suelo | ✔ |

---

## 4. Pruebas automáticas (pytest)

```
$ python -m pytest pruebas -q
...................................................                      [100%]
51 passed in 1.35s
```

Contenido de las pruebas:

### `pruebas/test_fisica.py` (28 pruebas)

* Segunda ley de Newton y aceleración total (`F/m`, `a + F/m`).
* Posición y velocidad en un instante (comparadas con el cálculo manual).
* Tiempo de caída con y sin velocidad vertical inicial.
* Independencia del tiempo de caída respecto de la masa.
* El cuerpo nunca baja del suelo; la simulación termina al impactar o al agotarse el tiempo.
* Casos `g = 0`, `h = 0`, velocidad inicial negativa, velocidad de impacto.
* Recorte de tiempos fuera de rango.
* Validaciones: masa ≤ 0, gravedad negativa, altura negativa, tiempo 0, NaN,
  mensajes en español y sin duplicados.
* Coherencia de las series temporales y del resumen.

### `pruebas/test_experimentos.py` (13 pruebas)

* Numeración consecutiva de experimentos.
* Columnas exactas de la tabla comparativa.
* Guardar y cargar el historial (JSON) conservando los datos.
* Archivo corrupto tolerado.
* Limpieza del historial.
* Exportación a CSV (encabezado + filas).
* Búsqueda por número y eliminación.
* Recálculo de la trayectoria desde los parámetros guardados.

### `pruebas/test_graficas.py` (10 pruebas)

* La figura de simulación tiene 6 paneles con títulos, unidades, leyenda y cuadrícula.
* La comparación superpone las etiquetas de cada experimento.
* La gráfica de resumen funciona aunque `t caída` sea infinito.
* Guardado en PNG.
* Gráfica en tiempo real: preparar, actualizar, limpiar y caso sin caída.

---

## 5. Verificación de la escena 3D

La escena se construyó y se actualizó de forma programática en distintos
instantes para comprobar que todos los objetos responden (sin navegador, usando
el propio motor de VPython):

| Verificación | Resultado |
|---|---|
| Creación de la escena (piso, cuadrícula, ejes X/Y/Z, esfera, halo, sombra) | ✔ 65 objetos de entorno + cuerpo |
| `preparar` coloca la esfera en `(x₀, h₀)` y ajusta `scene.range` | ✔ esfera en `<0, 10, 0>`, rango 9.35 |
| Actualización en `t = 0, 0.5, 1.0, 1.42 s` | ✔ posición, altura, HUD y etiquetas correctas |
| Flechas de velocidad, aceleración, fuerza y gravedad | ✔ escaladas y con etiqueta (`|v| = 15.10 m/s`, `a`, `F`, `g`) |
| Trayectoria acumulada y `limpiar_trayectoria` | ✔ 4 puntos → 0 puntos → 1 punto al reanudar |
| Vistas de cámara (general, lateral, frontal, aérea, seguir) | ✔ posiciones de cámara distintas y coherentes |
| Casos especiales (`g = 0`, `m = 50 kg`, `F = −200 N`) | ✔ flechas ocultas cuando corresponde, escena reescalada |
| Carga en segundo plano (la ventana no se congela) | ✔ la escena se incorpora cuando el navegador conecta |
| Importación de VPython desde un hilo secundario | ✔ `sin_manejadores_de_senales` evita el error de `signal.signal` y restaura la señal |

> En Windows, la escena se muestra en la pestaña del navegador que abre VPython;
> las capturas de la escena 3D deben tomarse en ese equipo.

---

## 6. Lista de verificación de requisitos

| Requisito de la actividad | Dónde está implementado | Estado |
|---|---|---|
| Python como lenguaje principal | Todo el proyecto | ✔ |
| VPython para el 3D | `simulacion_3d.py` | ✔ |
| Matplotlib para gráficas | `graficas.py` | ✔ |
| NumPy para los cálculos | `fisica.py` (series vectorizadas) | ✔ |
| Tkinter para la interfaz | `interfaz.py` | ✔ |
| Ejecutable desde VS Code en Windows | `main.py`, `.vscode/launch.json`, README | ✔ |
| Suelo con cuadrícula, ejes X-Y-Z | `simulacion_3d._reconstruir_entorno` | ✔ |
| Esfera con iluminación y materiales | `simulacion_3d._construir_cuerpo` | ✔ |
| Cámara observable / vistas | `configurar_camara` + selector en la interfaz | ✔ |
| Trayectoria visual | `curve` que crece con el movimiento | ✔ |
| Indicadores de posición (sombra, línea de altura, HUD) | `actualizar` | ✔ |
| Vectores de velocidad, aceleración, fuerza y gravedad | `_dibujar_vector`, `flecha_gravedad` | ✔ |
| Siete variables configurables con unidades | `ControlVariable` + `DEF_CONTROLES` | ✔ |
| Fórmulas de Newton, MRUA y caída libre | `fisica.ModeloMovimiento` | ✔ |
| Sin divisiones por cero ni valores inválidos | `validar()` + `masa > 0` + `g = 0` controlado | ✔ |
| El cuerpo no atraviesa el suelo | `y = max(y, 0)`, fin al impactar | ✔ |
| Cálculo separado de la animación | `fisica.py` no importa Tkinter ni VPython | ✔ |
| Botones INICIAR / PAUSAR / REANUDAR / REINICIAR / LIMPIAR | `interfaz.py` | ✔ |
| Animación fluida y sin bloquear la interfaz | bucle con `after(16 ms)` | ✔ |
| Panel de resultados en tiempo real (11 valores) | `_crear_panel_resultados` + `_refrescar_resultados` | ✔ |
| `v = √(vx²+vy²)` y `Ec = ½mv²` | `fisica.evaluar` | ✔ |
| Gráficas de x, y, vx, vy, a (+Ec) con títulos, ejes, unidades, cuadrícula y leyendas | `graficas.crear_figura_simulacion` | ✔ |
| Gráficas actualizadas después de cada simulación | `preparar`/`ver_graficas` | ✔ |
| Comparación de experimentos con tabla de 8 columnas | `experimentos.py` + `VentanaComparacion` | ✔ |
| Comparación gráfica de dos o más experimentos | pestañas “Curvas comparadas” y “Resumen en barras” | ✔ |
| Validación de campos y mensajes comprensibles | `fisica.validar`, `ControlVariable._al_escribir` | ✔ |
| Control de inicio y pausa | máquina de estados en `interfaz.py` | ✔ |
| Reinicio correcto y limpieza de gráficas | `reiniciar_simulacion`, `preparar` | ✔ |
| Conservación del historial | `datos/experimentos.json` | ✔ |
| Estabilidad en simulaciones consecutivas | 51 pruebas + flujo completo automatizado | ✔ |
| Estructura de archivos solicitada | `main`, `fisica`, `simulacion_3d`, `graficas`, `interfaz`, `experimentos`, `requirements`, `README` | ✔ |
| Documentación académica | `README.md` + `documentacion/` | ✔ |

---

## 7. Cómo reproducir las pruebas

```bat
:: 1. Demostración con verificación matemática
python main.py --demo

:: 2. Pruebas automáticas
pip install pytest
python -m pytest pruebas -v

:: 3. Prueba manual recomendada
python main.py
::   → cargar "Experimento 1" → INICIAR → esperar
::   → cargar "Experimento 2" → INICIAR → esperar
::   → seleccionar las dos filas del historial → Comparar seleccionados
```

La salida esperada del modo `--demo` termina con:

```
RESULTADO: todas las comprobaciones coinciden con las fórmulas. ✔
```

---

## Pruebas de la versión web (`web/index.html`)

La versión web tiene su propio conjunto de pruebas automáticas. Se ejecutan con
Node.js, sin navegador:

```bash
bash scripts/probar_web.sh
```

| Archivo | Qué comprueba | Resultado |
|---|---|---|
| `web/pruebas/motor.test.js` | Física del HTML contra los mismos números del modo `--demo`: aₓ = 2,0 y 0,4 m/s², t = 1,4278 s, x = 6,3223 m, \|v\| = 15,1819 m/s, Ec = 230,49 J, caída libre desde 20 m (19,8091 m/s), instante t = 1 s (x = 4,000 m, y = 5,095 m, vₓ = 5,000 m/s, v_y = −9,81 m/s), validaciones (masa 0, gravedad 0, tiempo 0, altura negativa), casos límite (altura 0, tiempo menor que la caída, el cuerpo no atraviesa el suelo) y la caída con arrastre (pesado vs ligero) | **55/55** |
| `web/pruebas/dom.test.js` | Interfaz completa con un DOM simulado: carga del script, panel de resultados, avance de la animación hasta el impacto, pausa/reanudación, reinicio, limpiar trayectoria, registro en el historial (8 columnas), comparación 2 kg vs 10 kg, caída comparada pesado/ligero con su animación y validaciones, presets, errores y exportación CSV | **48/48** |

La versión web también comprueba la **caída con resistencia del aire**
(sección «pesado vs ligero»). Con una esfera de 0,30 m de diámetro
(k = ½·ρ·Cd·A = 0,020349 kg/m, aire ρ = 1,225 kg/m³, Cd = 0,47):

| Magnitud | 0,05 kg (ligero) | 10 kg (pesado) |
|---|---|---|
| Velocidad límite √(mg/k) | 4,91 m/s | 69,43 m/s |
| Tiempo de caída desde 10 m | 2,3837 s | 1,4327 s |
| Rapidez de impacto | 4,909 m/s | 13,866 m/s |
| Energía cinética al llegar | 0,602 J | 961,31 J |

En el vacío los dos tardan **1,4278 s**: la diferencia se debe únicamente al
aire. Además se verifica que, con un arrastre de 0, el resultado coincide con el
analítico hasta la sexta cifra, que ninguna muestra baja de y = 0 y que en una
caída larga (2000 m) la rapidez final coincide con √(mg/k).

Si Node.js no está instalado, el script lo indica y termina sin error: las
pruebas de la versión web son un extra, el simulador funciona igual abriendo el
archivo en el navegador.
