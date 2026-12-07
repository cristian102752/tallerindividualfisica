# Guía para presentar el simulador al instructor

**Proyecto:** Simulador 3D de movimiento de los cuerpos y caída libre
**Programa:** ADSO · SENA

Esta guía está escrita en lenguaje sencillo: sirve para explicar el programa en
clase y para responder las preguntas habituales del instructor.

---

## 1. Explicación corta (1 minuto)

> “El programa simula en 3D cómo se mueve un cuerpo cuando cambiamos su masa, su
> velocidad inicial, la fuerza que le aplicamos, la gravedad, el tiempo o la
> altura desde la que cae. Calcula la posición y la velocidad en cada instante con
> las fórmulas de la física, las dibuja en una escena tridimensional y guarda cada
> experimento para poder compararlos y ver qué variable cambió el resultado.”

---

## 2. Qué problema resuelve

En física, la caída libre y el movimiento uniformemente acelerado se aprenden con
fórmulas en el tablero, pero es difícil *ver* cómo cada variable afecta al
movimiento. Por ejemplo:

* Si aumento la masa, ¿cae más rápido? (**No**: llega al suelo en el mismo tiempo,
  pero avanza menos horizontalmente).
* Si aplico una fuerza mayor, ¿qué pasa? (Se acelera más: `a = F/m`).
* Si no hubiera gravedad, ¿qué pasaría? (El cuerpo no baja nunca).

El simulador permite responder esas preguntas **experimentando**, no memorizando.

---

## 3. Cómo funciona el programa (arquitectura explicada fácil)

El programa está dividido en partes, cada una con una tarea:

| Archivo | En palabras sencillas |
|---|---|
| `fisica.py` | El “cerebro”: aplica las fórmulas y valida los datos. No dibuja nada. |
| `simulacion_3d.py` | El “escenario”: crea la esfera, el piso cuadriculado, los ejes y las flechas con VPython. |
| `graficas.py` | El “graficador”: construye las figuras de Matplotlib. |
| `interfaz.py` | La “ventana”: controles, botones, panel de resultados e historial. |
| `experimentos.py` | El “archivo”: guarda los experimentos y permite compararlos. |
| `main.py` | La “puerta de entrada”: arranca todo. |

**Secuencia que ocurre al pulsar INICIAR:**

1. La interfaz lee las siete variables y las valida (`masa > 0`, números válidos…).
2. `fisica.py` crea un modelo y calcula la trayectoria completa (1201 muestras con NumPy).
3. La escena 3D coloca la esfera en la posición inicial y ajusta el tamaño de la escena.
4. Un temporizador de Tkinter (`after`) avanza el tiempo real y, en cada fotograma,
   pide al modelo la posición y la velocidad: `modelo.evaluar(t)`.
5. La esfera, la trayectoria, los vectores y el panel de resultados se actualizan.
6. Al llegar al suelo o al tiempo límite, la animación se detiene y el experimento
   se guarda en el historial.

> **Punto clave para el instructor:** la animación **no inventa** trayectorias;
> sólo consulta las ecuaciones del motor físico. Así, lo que se ve en 3D coincide
> con las gráficas y con la tabla.

---

## 4. Variables que se pueden modificar

| Variable | Unidad | Para qué sirve |
|---|---|---|
| Masa | kg | Cambia la aceleración que produce una fuerza (`a = F/m`) |
| Velocidad inicial | m/s | Condición inicial horizontal (puede ser negativa o cero) |
| Aceleración configurada | m/s² | Aceleración horizontal adicional |
| Fuerza aplicada | N | Se transforma en aceleración con la segunda ley de Newton |
| Gravedad | m/s² | Controla la caída (9.81 en la Tierra; 0 = sin gravedad) |
| Tiempo | s | Duración máxima de la simulación |
| Altura inicial | m | Altura de partida; define el tiempo de caída |

Opcionales: velocidad vertical inicial y posición inicial X.
También se puede cambiar la velocidad de reproducción y la vista de la cámara.

---

## 5. Fórmulas utilizadas y qué significa cada una

| Fórmula | Lectura |
|---|---|
| `F = m · a` | La fuerza neta sobre un cuerpo es masa por aceleración |
| `a = F / m` | Despejando: la aceleración que produce una fuerza |
| `ax = a + F/m` | Aceleración horizontal total (la configurada + la de la fuerza) |
| `x(t) = x₀ + v₀t + ½axt²` | Posición horizontal en el instante `t` (MRUA) |
| `vx(t) = v₀ + axt` | Velocidad horizontal: crece (o decrece) linealmente |
| `y(t) = h₀ + vy₀t − ½gt²` | Altura en el instante `t` (caída libre) |
| `vy(t) = vy₀ − gt` | Velocidad vertical: se hace negativa porque cae |
| `t_caída = √(2h₀/g)` | Tiempo que tarda en llegar al suelo (con `vy₀ = 0`) |
| `v = √(vx² + vy²)` | Rapidez total (módulo del vector velocidad) |
| `Ec = ½mv²` | Energía cinética del cuerpo |

**¿Cómo se calculan la posición y la velocidad?** Se reemplaza el tiempo `t` en
las ecuaciones. Por ejemplo, con `m = 2 kg`, `F = 4 N`, `v₀ = 3 m/s` y `h₀ = 10 m`,
en `t = 1 s`:

```
ax = 0 + 4/2 = 2 m/s²
x  = 3·1 + ½·2·1² = 4.00 m
y  = 10 − ½·9.81·1² = 5.095 m
vx = 3 + 2·1 = 5.00 m/s
vy = 0 − 9.81·1 = −9.81 m/s
v  = √(25 + 96.24) = 11.01 m/s
Ec = ½·2·11.01² = 121.24 J
```

Todas esas cifras aparecen en el panel de resultados del programa.

---

## 6. Cómo se comparan los experimentos

1. Cada simulación terminada se guarda en el historial (JSON).
2. La tabla muestra: **experimento, masa, v₀, fuerza, aceleración, tiempo de
   caída, desplazamiento horizontal y velocidad final**.
3. Se seleccionan dos o más filas con **Ctrl + clic** y se pulsa *Comparar
   seleccionados*.
4. El programa abre dos pestañas: **curvas superpuestas** (x, y, vx, |v|) y
   **resumen en barras** (tiempo de caída, desplazamiento, velocidad final).

**Ejemplo que conviene mostrar en la exposición:**

| Exp. | Masa | v₀ | F | Aceleración | t caída | Desplazamiento |
|---|---|---|---|---|---|---|
| 1 | 2 kg | 3 m/s | 4 N | 2.000 m/s² | 1.428 s | 6.32 m |
| 2 | 10 kg | 3 m/s | 4 N | 0.400 m/s² | 1.428 s | 4.69 m |

Conclusión: **la masa no cambia el tiempo de caída** (la gravedad acelera igual a
todos los cuerpos), pero **sí cambia la aceleración horizontal y el desplazamiento**,
porque `a = F/m`.

---

## 7. Guion sugerido de 5 minutos

| Tiempo | Qué hacer / decir |
|---|---|
| 0:00 – 0:30 | Presentar el objetivo: “simulador 3D para estudiar movimiento y caída libre”. Mostrar la ventana y la escena 3D en el navegador. |
| 0:30 – 1:30 | Señalar el panel izquierdo: las siete variables. Explicar que la masa debe ser mayor que cero y por qué (`F/m`). |
| 1:30 – 2:30 | Cargar “Experimento 1” y pulsar INICIAR. Mientras se mueve la esfera, señalar: trayectoria, flechas de velocidad/aceleración/fuerza/gravedad y el panel de resultados cambiando. |
| 2:30 – 3:10 | Pulsar PAUSAR y REANUDAR; explicar que la interfaz no se bloquea porque la animación usa `after()` y no un bucle infinito. |
| 3:10 – 4:00 | Abrir “Ver las 6 gráficas” y mostrar x(t), y(t), vx(t), vy(t) y a(t) con sus unidades. Señalar la línea del impacto. |
| 4:00 – 4:40 | Cargar “Experimento 2” (10 kg), simular, seleccionar los dos experimentos en el historial y abrir la comparación. Explicar la conclusión física. |
| 4:40 – 5:00 | Cerrar con la validación: `python main.py --demo` compara los resultados del programa con los cálculos hechos a mano (todos coinciden). |

---

## 8. Preguntas frecuentes del instructor (con respuesta)

**¿Por qué la esfera de 10 kg no cae más rápido?**
Porque la aceleración de la gravedad no depende de la masa: `y(t) = h₀ − ½gt²`.
La masa influye en la aceleración que produce una fuerza horizontal (`a = F/m`),
no en la caída libre sin rozamiento.

**¿Dónde está la segunda ley de Newton en el programa?**
En `fisica.py`, en `aceleracion_horizontal`: `a_configurada + F/m`. Además se
reporta la fuerza equivalente `F = m·ax`.

**¿Qué pasa si el cuerpo llega al suelo antes del tiempo configurado?**
La simulación termina en ese instante (como indica el enunciado) y la altura se
mantiene en 0: el cuerpo nunca atraviesa el suelo.

**¿Cómo evitan dividir entre cero?**
La masa se valida antes de calcular: si es 0 o negativa, se muestra un error y no
se crea el modelo. Además, si `g = 0` se detecta que no hay caída (`inf` controlado).

**¿Por qué la animación no congela la ventana?**
Porque no se usa `time.sleep` en el hilo principal: Tkinter programa cada
fotograma con `after(16, ...)` y así puede atender los clics.

**¿Por qué VPython se ve en el navegador?**
VPython 7 dibuja con WebGL en el navegador y Python le envía los cambios por un
servidor local. Es el modo de funcionamiento normal de la librería.

**¿Los datos se pierden al cerrar?**
No: el historial se guarda en `datos/experimentos.json` y se recarga al iniciar.

**¿Qué pasa si VPython no está instalado?**
El programa avisa y continúa sin escena 3D: los cálculos, el panel y las gráficas
siguen funcionando (modo de reserva).

---

## 9. Evidencias que conviene tener a mano

* `python main.py --demo` en la terminal: tabla + verificación matemática.
* `python -m pytest pruebas` : 51 pruebas correctas.
* `datos/experimentos.json` y `datos/experimentos.csv`: historial guardado.
* `salidas/*.png`: gráficas generadas.
* `documentacion/PRUEBAS_Y_VALIDACION.md`: cálculos manuales comparados.

---

## 10. Glosario rápido

* **MRUA:** movimiento rectilíneo uniformemente acelerado (aceleración constante).
* **Caída libre:** movimiento vertical bajo la única acción de la gravedad.
* **Vector:** flecha que representa una magnitud con dirección y sentido.
* **Trayectoria:** camino que sigue el cuerpo en el espacio.
* **Energía cinética:** energía asociada al movimiento, `½mv²`.
* **Validación:** comprobación de que los datos introducidos son correctos.
