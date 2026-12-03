Esta plantilla está hecha para desarrollar los trabajos prácticos correspondientes a la materia Fundamentos del procesamiento de imágenes, correspondiente al último año de Ingeniería en Computación.

* Para cada trabajo práctico tiene su correspondiente branch.
* Siempre antes de comenzar a trabajar traer los cambios actuales con git pull.

## Estructura

| Carpeta | Contenido |
|---|---|
| `01_informe_explicativo/` | Informe en LaTeX. Cada sección o ejercicio tiene su `.tex` en `partes/` y sus imágenes en una subcarpeta de `img/`. Se compila con `latexmk` desde esa carpeta |
| `02_presentacion/` | Presentación en Beamer (ver `02_presentacion/README.md`) |
| `code/` | Código y Jupyter de cada trabajo (ver `code/README.md`) |
| `docs/` | Plan de trabajo y figuras del análisis |

* Antes de entregar el trabajo final actualizar la fecha dentro de `01_informe_explicativo/partes/titulo.tex` y de `02_presentacion/config/estilo.tex` (al final, en `\date`).
