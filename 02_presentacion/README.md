<!-- LTeX: enabled=false -->
# Presentación del trabajo final en Beamer

Esta carpeta tiene la presentación del trabajo final: mapas corneales Orbscan y Pentacam (adquisición, rótulos y mapeo de pseudocolor). Usa la estética del artefacto de Lucas: fondo crema, títulos numerados en naranja (1.1, 2.1...), figuras en tarjetas blancas con tres puntos debajo, y carátula, aperturas de sección y cierre en azul noche. Las síntesis van sobre el fondo crema. Las figuras ocupan todo el espacio libre de cada diapositiva, con márgenes de 0,45 cm, porque se proyectan con poco contraste.

## Compilar

Desde esta carpeta:
```
latexmk
```
Genera `Presentacion.pdf` y deja los auxiliares en `build/`.

Criterio: **0 advertencias**. En Beamer, un `Overfull` casi siempre es algo que se sale de la hoja aunque no se note.

## Estructura

| Archivo | Contenido |
|---|---|
| `main.tex` | Orden de la presentación |
| `config/estilo.tex` | Paquetes, colores, pie de página, títulos, macros, carátula, aperturas de sección, cierre y datos de la portada |
| `partes/00-caratula.tex` | Carátula (la arma `\caratula`, en `config/estilo.tex`) |
| `partes/01-indice.tex` | Índice con las tres secciones y sus subsecciones |
| `partes/02-adquisicion.tex` | Parte 1: queratocono, principio de medición, cadena de adquisición, resolución, bits, luminancia, compresión, cobertura y síntesis |
| `partes/03-rotulado.tex` | Parte 2: qué son los rótulos y por qué sacarlos, detección, antes y después, oclusión, paquimetría y síntesis |
| `partes/04-mapeo.tex` | Parte 3: escalas, calibración, mapeo, formato común, validación con el modelo, por qué falla y síntesis |
| `partes/05-temas.tex` | Temas de la materia: los 18 temas del programa y la parte del trabajo donde se aplica cada uno |
| `partes/06-cierre.tex` | Preguntas y agradecimientos |
| `img/` | Logos, mapas de ejemplo, pasos de detección y de mapeo, y recortes de Grad-CAM |
| `figuras_presentacion.py` | Genera las imágenes de pasos (`rot_*`, `map_*`) y los recortes de Grad-CAM (`gc_*`) en `img/` |
| `prototipo/` | Variantes viejas A, B y C, descartables, con sus partes propias en `prototipo/partes/` |
| `.latexmkrc` | Salida `Presentacion.pdf`, auxiliares en `build/` |

Las figuras del informe y del análisis no se copian: se toman de `../01_informe_explicativo/img/tf/` y de `../docs/figuras/` con `\graphicspath`. Si se regeneran con `code/tf/figuras_tf.py`, la presentación las toma solas.

Para regenerar las imágenes de `img/` (los recortes de Grad-CAM necesitan la carpeta con `2.webp`, `3.png` y `4.png`):
```
python 02_presentacion/figuras_presentacion.py <carpeta con las imágenes de Grad-CAM>
```

## Macros propias

- Entorno `diapo`: `\begin{diapo}{1.2}{Título} ... \end{diapo}` es una diapositiva con el número en naranja. Para "(1 de 2)" se agrega `\framesubtitle{(1 de 2)}` al principio.
- Entorno `sintesis`: `\begin{sintesis}{de los resultados de ...}` es la síntesis de una parte, con una tabla `tablasintesis`.
- `\abrir{n}{título}{subtítulo}{ítems}{subsecciones}`: apertura de sección con lo que se analiza.
- `\tres{a}{b}{c}`: tres puntos en columnas debajo de una figura. `\figlado{figura}{ítems}`: figura a la izquierda y puntos a la derecha.
- `\tarjeta{...}`: tarjeta blanca para una figura. `\tarjetacolor{ancho}{color}{título}{texto}`: tarjeta con borde superior de color.
- `\paso{ancho}{imagen}{número}{título}{texto}` y `\flechapaso`: pasos numerados con imagen.
- `\orbt{...}`, `\pent{...}` y `\dest{...}`: palabras en el azul de Orbscan, el verde de Pentacam o en negrita.
- `\matrizconf{VN}{FP}{FN}{VP}{etiqueta}`: matriz de confusión con los aciertos en azul y los errores en rojo. Filas: clase real; columnas: clase predicha.
- Entorno `tabla`: tabla con encabezado azul noche y líneas suaves.

Las variantes de `prototipo/` usan el estilo anterior (`config/packages.tex`, `config/formato.tex`, `config/datos.tex`, `config/tikz.tex`, `prototipo/partes/00-portada.tex` y `prototipo/partes/99-final.tex`). Si se borra `prototipo/`, esos archivos también se pueden borrar.
