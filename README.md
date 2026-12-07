# tallerindividualfisica

Actividad práctica del **SENA · ADSO**: **Simulador 3D de física — movimiento de
los cuerpos y caída libre**.

El proyecto completo está en la carpeta **[`SIMULADOR_FISICA_3D/`](SIMULADOR_FISICA_3D/)**.

---

## Inicio rápido

```bat
cd SIMULADOR_FISICA_3D
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

python main.py            :: interfaz + escena 3D en el navegador
python main.py --demo     :: demostración por consola + gráficas PNG
```

En Linux/macOS: `source .venv/bin/activate` y `python3 main.py`.

**¿Sin computador a mano?** También se puede ejecutar en **GitHub Codespaces**:
abre el repositorio → *Code* → *Codespaces* (elige la rama del Pull Request) y en
la terminal:

**Sin instalar nada:** abra `SIMULADOR_FISICA_3D/web/index.html` (o
`bash SIMULADOR_FISICA_3D/scripts/servir_web.sh` y visite el puerto 8000). Es la
misma simulación —motor físico, escena, panel, gráficas, historial y
comparación— en un único archivo HTML.

Con Python:

```bash
cd SIMULADOR_FISICA_3D
python main.py --demo          # resultados y gráficas PNG
bash scripts/iniciar_codespace.sh      # escritorio en el navegador (puerto 6080) + simulador
```

También se puede lanzar desde la raíz del repositorio: `python main.py --demo`
(ese `main.py` reenvía al programa de `SIMULADOR_FISICA_3D/`).

Guía paso a paso: [`SIMULADOR_FISICA_3D/documentacion/CODESPACES.md`](SIMULADOR_FISICA_3D/documentacion/CODESPACES.md).
La escena 3D de VPython requiere un navegador con acceso a localhost: conviene
ejecutarla en Windows.

---

## Contenido

| Archivo / carpeta | Descripción |
|---|---|
| `SIMULADOR_FISICA_3D/main.py` | Punto de entrada (interfaz, `--demo`, `--sin-3d`) |
| `SIMULADOR_FISICA_3D/fisica.py` | Motor de cálculo y validaciones |
| `SIMULADOR_FISICA_3D/simulacion_3d.py` | Escena 3D con VPython |
| `SIMULADOR_FISICA_3D/graficas.py` | Gráficas con Matplotlib |
| `SIMULADOR_FISICA_3D/interfaz.py` | Interfaz Tkinter y animación |
| `SIMULADOR_FISICA_3D/experimentos.py` | Historial y comparación de experimentos |
| `SIMULADOR_FISICA_3D/README.md` | Documentación completa del proyecto |
| `SIMULADOR_FISICA_3D/documentacion/` | Guía de presentación, pruebas y capturas |
| `SIMULADOR_FISICA_3D/pruebas/` | 51 pruebas automáticas (pytest) |

## Documentación

* **[README del proyecto](SIMULADOR_FISICA_3D/README.md)** — instalación,
  variables, fórmulas, módulos, ejemplos y solución de problemas.
* **[Guía de presentación](SIMULADOR_FISICA_3D/documentacion/GUIA_PRESENTACION.md)** —
  explicación sencilla para el instructor y guion de exposición.
* **[Pruebas y validación](SIMULADOR_FISICA_3D/documentacion/PRUEBAS_Y_VALIDACION.md)** —
  cálculos manuales vs. programa y lista de verificación de requisitos.
