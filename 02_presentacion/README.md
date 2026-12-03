<!-- LTeX: enabled=false -->
# Presentación del trabajo final en Beamer

Esta carpeta tiene la presentación del trabajo final: mapas corneales Orbscan y Pentacam (adquisición, rótulos y mapeo de pseudocolor). Sigue la plantilla de la presentación del PFI (colores, pie de página, pelota con el número de tema e índice de contenidos).

## Estado

La presentación final sigue la variante de **preguntas** (la B de los prototipos, que se borraron y quedan en el historial de git). Cada tema del índice es una pregunta del plan, cada diapositiva abre con una afirmación que la responde y muestra su evidencia, y la etiqueta azul de arriba a la derecha (`\materia{...}`) indica la unidad y el tema de la materia que se aplica en esa diapositiva. Son 22 diapositivas más 2 de respaldo después del cierre.

| Tema | Archivo | Diapositivas |
|---|---|---|
| 01. El problema y las hipótesis | `partes/01-problema.tex` | 2 |
| 02. ¿Qué se pierde al adquirir? | `partes/02-adquisicion.tex` | 3 |
| 03. ¿Los rótulos sesgan al modelo? | `partes/03-sesgo.tex` | 2 |
| 04. ¿Cómo se sacan los rótulos? | `partes/04-eliminacion.tex` | 2 |
| 05. ¿Se puede convertir la paleta? | `partes/05-mapeo.tex` | 4 |
| 06. ¿Lo confirma el modelo? | `partes/06-modelo.tex` | 3 |
| 07. Respuestas y próximos pasos | `partes/07-respuestas.tex` | 1 |
| 08. Temas de la materia | `partes/90-temas.tex` | 1 |
| Respaldo (Grad-CAM Pentacam, huecos y JPEG) | `partes/98-respaldo.tex` | 2 |

## Compilar

Desde esta carpeta:
```
latexmk
```
Genera `Presentacion.pdf` (ignorado por git) y deja los auxiliares en `build/`.

Criterio: **0 advertencias**. En Beamer, un `Overfull` casi siempre es algo que se sale de la hoja aunque no se note.

## Estructura

| Archivo | Contenido |
|---|---|
| `config/packages.tex` | Paquetes y rutas de las figuras |
| `config/formato.tex` | Colores, pie de página, título de cada diapositiva y macros |
| `config/datos.tex` | Título, autores, institución y fecha de la portada |
| `config/tikz.tex` | Estilos `caja` y `flecha` para los diagramas |
| `main.tex` | Índice y orden de las partes |
| `partes/00-portada.tex` | Portada con los logos de la UNaM y la FI |
| `partes/01` a `07` | Desarrollo, un archivo por tema del índice |
| `partes/98-respaldo.tex` | Diapositivas de respaldo, después del cierre |
| `partes/90-temas.tex` | Temas de la materia: los 18 temas del programa y la parte del trabajo donde se aplica cada uno |
| `partes/99-final.tex` | Preguntas y agradecimientos |
| `img/` | Logos y recortes de los mapas originales para la diapositiva del problema |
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
- `\materia{texto}`: etiqueta azul con la unidad y el tema de la materia de la diapositiva.
- `\afirmacion{texto}`, `\evidencia{texto}` y `\dato[ancho]{cifra}{qué es}`: afirmación, nota al pie gris y cifra en recuadro.
- `\pesa{y}{normal}{QC}{color}`: barra del gráfico de bandas por clase.
