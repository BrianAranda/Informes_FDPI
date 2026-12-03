<!-- LTeX: enabled=false -->
# Presentación del trabajo final en Beamer

Esta carpeta tiene la presentación del trabajo final: mapas corneales Orbscan y Pentacam (adquisición, rótulos y mapeo de pseudocolor). Sigue la plantilla de la presentación del PFI (colores, pie de página, pelota con el número de tema e índice de contenidos).

## Estado

Todavía no hay `main.tex`. Hay tres variantes en `prototipo/` para que el grupo elija una. La elegida pasa a `partes/` y a `main.tex`, y la carpeta `prototipo/` se puede borrar.

| Variante | Archivo | Idea | Diapositivas |
|---|---|---|---|
| A, por partes | `prototipo/prototipo_A_por_partes.tex` | El mismo orden que el informe. Cada parte abre con su pregunta, muestra figuras y tablas, y cierra con una idea clave | 28 |
| B, preguntas | `prototipo/prototipo_B_preguntas.tex` | Cada tema del índice es una pregunta de `docs/plan.md`. Cada diapositiva abre con una afirmación que la responde, una figura grande y cifras en recuadros | 23 |
| C, recorrido | `prototipo/prototipo_C_recorrido.tex` | Se sigue la imagen por cinco etapas (Equipo, Archivo, Rótulos, Paleta, Modelo) con una franja fija. Un marcador de las hipótesis H1 y H2 se actualiza, y el mismo diagrama abre con preguntas y cierra con respuestas | 23 |

Las tres tienen la misma portada, un índice de contenidos como el del PFI, las matrices de confusión del modelo del PFI y de la última capa reentrenada, la tabla de temas de la materia antes de las preguntas y el cierre.

## Compilar

Una variante, desde esta carpeta (dos pasadas, para el total de páginas):
```
pdflatex -output-directory=prototipo/build prototipo/prototipo_A_por_partes.tex
```
El PDF queda en `prototipo/build/`.

Cuando exista `main.tex`, alcanza con `latexmk`, que genera `Presentacion.pdf` y deja los auxiliares en `build/`.

Criterio: **0 advertencias**. En Beamer, un `Overfull` casi siempre es algo que se sale de la hoja aunque no se note.

## Estructura

| Archivo | Contenido |
|---|---|
| `config/packages.tex` | Paquetes y rutas de las figuras |
| `config/formato.tex` | Colores, pie de página, título de cada diapositiva y macros |
| `config/datos.tex` | Título, autores, institución y fecha de la portada |
| `config/tikz.tex` | Estilos `caja` y `flecha` para los diagramas |
| `partes/00-portada.tex` | Portada con los logos de la UNaM y la FI. El índice va en cada variante |
| `partes/90-temas.tex` | Temas de la materia: los 18 temas del programa y la parte del trabajo donde se aplica cada uno |
| `partes/99-final.tex` | Preguntas y agradecimientos |
| `img/` | Logos y recortes de los mapas originales para la diapositiva del problema |
| `prototipo/` | Variantes descartables de la presentación |
| `.latexmkrc` | Salida `Presentacion.pdf`, auxiliares en `build/` |

Las figuras no se copian: se toman de `../01_informe_explicativo/img/tf/` (las del informe) y de `../docs/figuras/` (las del análisis), con `\graphicspath`. Si se regeneran con `code/tf/figuras_tf.py`, la presentación las toma solas.

## Macros propias

Heredadas del PFI:
- `\tema{NN}`: número de la pelota de las diapositivas que siguen. El título de la diapositiva es el tema del índice.
- `\temaindice{NN}{Tema}`: renglón del índice.
- `\idea{texto}`: caja gris con borde azul para la idea clave.
- `\linea{ancho}{número}{título}{ítems}`: caja de un próximo paso.
- Entorno `tabla`: tabla con encabezado azul y líneas horizontales grises.

Propias del trabajo final:
- `\matrizconf{VN}{FP}{FN}{VP}{etiqueta}`: matriz de confusión con los aciertos en azul y los errores en rojo. Filas: clase real; columnas: clase predicha.
- `\veredicto{color}{texto}`: estado de una hipótesis.
- `\variante{nombre}`: etiqueta roja "PROTOTIPO" de las variantes. No va en la versión final.
