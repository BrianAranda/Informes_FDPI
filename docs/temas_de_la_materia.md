# Trabajo Final FPDI: temas de la materia que abarca

El TF trabaja con los mapas corneales en pseudocolor de dos topógrafos, Orbscan 3 (dataset CornOrb) y Pentacam (dataset de Kaggle), y tiene tres partes: **adquisición**, **rotulado** y **mapeo de pseudocolor Pentacam → Orbscan**.

La numeración de las unidades (U1 a U4) está tomada de [relevamiento.md](relevamiento.md), no del programa oficial de la cátedra.

## Resumen por unidad

| Unidad | Temas | Dónde aparecen en el TF |
|---|---|---|
| U1: Adquisición y formatos | Formación de la imagen, muestreo, resolución, profundidad de bits, formatos y compresión | Parte 1 (1a a 1g) |
| U2: Color, histogramas y operaciones geométricas | Espacios de color (RGB, HSV, Lab), paletas de pseudocolor, cuantización, histogramas, transformaciones geométricas e interpolación | Partes 1e, 2 y 3 |
| U3: Filtrado y morfología | Filtro de mediana, umbralización (Otsu), morfología, componentes conexas, inpainting | Partes 1g, 2 y 3 (lector de números y formato común) |
| U4: Descriptores y reconocimiento | Reconocimiento por plantillas, clustering, clasificación y evaluación con AUC | Parte 3 (lector de números, paletas) y parte 2 (¿los rótulos delatan el ojo?) |

## 1. Adquisición de imágenes (U1)

- **Principio de formación de la imagen** (1a): hendidura de luz + disco de Placido (Orbscan) contra cámara de Scheimpflug rotatoria (Pentacam). Muestreo parejo contra muestreo radial, más denso en el centro.
- **Cadena de adquisición y degradación** (1b): medición → escala de colores → informe → recorte → archivo. Qué información se pierde en cada paso (analogía RAW contra JPEG).
- **Resolución espacial** (1c): px/mm, µm por píxel, campo medido, píxeles útiles dentro del círculo de 9 mm, tamaño en memoria contra tamaño en disco.
- **Profundidad de bits y cuantización** (1d): contenedor de 24 bits contra bits efectivos (4,6 a 5,3 bits, 24 a 40 colores de banda). Conteo de colores únicos con histogramas.
- **Formatos y compresión** (1f): PNG (sin pérdida) contra JPEG (con pérdida). Recompresión a distintas calidades, estimación de la calidad JPEG (75) y submuestreo de croma 4:2:0. Se mide cuántos píxeles cambian de banda y el ΔE.
- **Calidad de la medición** (1g): máscara del área con datos válidos y fracción del círculo sin dato.

## 2. Color (U2)

- **Espacios de color**: RGB, HSV y CIELab. El Lab se usa como espacio perceptual para comparar colores y agruparlos.
- **Imágenes en pseudocolor y paletas** (1e y 3): el color codifica un número medido. Reconstrucción de las paletas de los dos equipos sin la barra de colores, ordenando los colores por vecindad espacial en el mapa.
- **Luminancia y conversión a escala de grises** (1e): las paletas no son monótonas en luminancia, así que pasar a gris junta valores distintos en el mismo gris.
- **Diferencia de color** (1f y 3): ΔE en Lab y asignación al color de paleta más cercano.
- **Cuantización de color** (3): k-means en Lab para extraer la paleta del Pentacam (JPEG con ruido).
- **Calibración color → valor físico** (3): paleta Orbscan calibrada con el CSV (bandas de 21 µm, ρ = 0,98) y paleta Pentacam calibrada con los números impresos. Hallazgo de dos escalas distintas en Kaggle, separadas con un EM simple.
- **Remapeo de pseudocolor** (3): cambio de paleta por valor físico (color Pentacam → µm → color Orbscan), comparado con el emparejamiento de histogramas por cuantiles entre los dos pools de imágenes.

## 3. Histogramas (U2)

- Histogramas de colores únicos por imagen (1d).
- **Emparejamiento de histogramas por cuantiles** (3, mapeo por pool): se igualan las distribuciones de colores de los ojos normales de los dos datasets. Se valida contra el mapeo físico (se aparta 41 µm en paquimetría).

## 4. Operaciones geométricas e interpolación (U2)

- **Espejado** (2): los ojos izquierdos se llevan a derechos. Se espeja respecto del centro del mapa y no de la imagen, porque un corrimiento de 1,6 px ya delata el ojo.
- **Transformaciones afines** (`warpAffine`) para centrar y reflejar.
- **Remuestreo a un formato común** (3): círculo de 9 mm a 54 px/mm.
- **Métodos de interpolación**: vecino más cercano en los mapas de pseudocolor (no inventa colores que no son datos), contra área y bicúbica.

## 5. Segmentación, filtrado y morfología (U3)

- **Umbralización**: binaria y de Otsu, para separar el disco con datos del fondo y aislar los dígitos.
- **Filtro de mediana** para limpiar ruido.
- **Morfología**: apertura, cierre y dilatación de máscaras.
- **Componentes conexas y contornos** (`connectedComponentsWithStats`, `findContours`): ubicar los recuadros con números y los dígitos.
- **Máscaras** para sacar los rótulos: en el Pentacam todo lo que está fuera del círculo de 9 mm, y en el Orbscan una plantilla de posiciones fijas.
- **Inpainting de Telea** (2): rellenar donde estaban los rótulos del Orbscan en el campo completo.
- **Transformada de distancia** (3, formato común): rellenar los píxeles sin color de paleta (números, líneas) con el color válido más cercano.

## 6. Reconocimiento, descriptores y clasificación (U4)

- **Reconocimiento de dígitos por plantillas** (3): lector propio que ubica los recuadros, aísla los dígitos y los compara por vecino más cercano contra 52 números etiquetados a mano (36 de 52 exactos, 44 de 52 con hasta 10 µm de error).
- **Clustering**: k-means en Lab para las paletas.
- **Clasificación y evaluación** (2): regresión logística que intenta adivinar si una imagen espejada era OD u OS, evaluada con AUC (0,5 es azar). Sirve para medir si los rótulos son un atajo (*shortcut learning*).
- **Correlación de Spearman** para validar que el orden de la paleta sigue al espesor.
- **Validación cuantitativa**: error medio contra los números impresos (15,5 µm en paquimetría, escala A, Test) y contra el espesor mínimo (16 a 20 µm).

## 7. Temas que aparecen solo en el relevamiento de ideas

[relevamiento.md](relevamiento.md) propone otras ideas que el prototipo no implementa. Sirven si hay que extender el trabajo o justificar por qué no se usaron.

- **Transformada de Hough** para el anillo de la pupila y los círculos de zona. Está usada en [verificaciones/anillo_pupilar.py](verificaciones/anillo_pupilar.py), no en el notebook.
- **FFT 2D y filtro de muesca** para sacar la grilla periódica del Orbscan.
- **Análisis armónico de Fourier** en coordenadas polares (`warpPolar`) sobre el mapa axial.
- **Polinomios de Zernike y momentos de Hu** como descriptores de forma.
- **Color Transfer de Reinhard** en Lab como línea de base del cambio de color.
- **Homografía y ORB** para ubicar los mapas dentro del informe o de una foto.
- **Registro por correlación de fase** (`phaseCorrelate`) para comparar los dos ojos de un paciente.
- **Métricas PSNR y SSIM** para evaluar el inpainting con marcas sintéticas.
- **Inpainting de Navier-Stokes** e interpolación biarmónica, para comparar con Telea.
