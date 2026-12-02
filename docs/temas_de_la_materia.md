# Trabajo Final FPDI: temas de la materia que abarca

El TF trabaja con los mapas corneales en pseudocolor de dos topógrafos, Orbscan 3 (dataset CornOrb) y Pentacam (dataset de Kaggle), y tiene tres partes: **adquisición**, **rotulado** y **mapeo de pseudocolor Pentacam → Orbscan**. Los temas están ordenados según las unidades del programa de la materia.

## Resumen por unidad

| Unidad del programa | Temas del TF | Dónde aparecen |
|---|---|---|
| U1. La imagen digital y su correcta adquisición | Equipos y principio de medición, cadena de adquisición, parámetros de la imagen (profundidad de bits, formato), calidad de la captura | Parte 1 (1a, 1b, 1d, 1f, 1g) |
| U2. Elementos de la imagen y transformaciones | Resolución, espacios de color, histogramas, ruido de compresión, transformaciones geométricas, umbralización | Parte 1 (1c a 1f), parte 2 y parte 3 |
| U3. Filtros de imágenes | Manipulación de histograma, filtro de mediana, filtros de vecindad (inpainting, relleno), morfología, operaciones lógicas con máscaras | Partes 2 y 3 |
| U4. Análisis espectral y de regiones | Segmentación por color, extracción de regiones, preprocesamiento para la red del PFI | Partes 2 y 3. El análisis espectral (FFT 2D) no se implementó |

## Unidad 1. La imagen digital y su correcta adquisición

**Equipos de adquisición y principio de medición** (1a)
- Orbscan 3: barrido con 40 hendiduras de luz más un disco de Placido para la curvatura anterior.
- Pentacam: cámara de Scheimpflug que gira y toma 25 cortes radiales.
- Consecuencia en el muestreo: parejo en el Orbscan, denso en el centro y ralo en la periferia en el Pentacam.

**Cadena de adquisición** (1b)
- Medición → escala de colores → informe o pantalla → recorte → archivo de imagen.
- Qué información se pierde en cada paso y por qué no se puede recuperar (analogía RAW contra JPEG).

**Elementos y parámetros de la imagen digital** (1d y 1f)
- Profundidad de bits: el contenedor es de 24 bits, pero el dato real son 24 a 40 colores de banda (4,6 a 5,3 bits efectivos).
- Formato: PNG (Orbscan, sin pérdida) contra JPEG (Kaggle, calidad estimada 75 con croma submuestreado 4:2:0).

**Condiciones para una captura adecuada** (1f y 1g)
- Recomendación de exportar en PNG o PDF y no en JPEG, porque la recompresión cambia de banda entre el 4 % y el 14 % de los píxeles.
- Áreas sin medición válida (párpados, zonas poco confiables marcadas con trama de puntos en el Pentacam) y fracción del círculo de 9 mm con dato real.

## Unidad 2. Elementos de la imagen y transformaciones

**Resolución y píxeles** (1c)
- px/mm, µm por píxel, campo medido y píxeles útiles dentro del círculo de 9 mm (el Orbscan tiene unas 6 veces más que Kaggle).
- Tamaño en memoria contra tamaño en disco.

**Espacios de color** (1e y parte 3)
- RGB, HSV y CIELab. El Lab se usa para comparar y agrupar colores porque es perceptual.
- Imágenes en pseudocolor: el color codifica un valor medido (µm o dioptrías) según una paleta.
- Luminancia de las paletas y conversión a escala de grises: como las paletas no son monótonas en luminancia, pasar a gris junta valores distintos en el mismo gris.
- Diferencia de color (ΔE) y asignación de cada píxel al color de paleta más cercano.
- Reconstrucción de las paletas de los dos equipos sin barra de colores y calibración color → valor físico (paleta Orbscan con el CSV, paleta Pentacam con los números impresos).

**Histograma** (1d)
- Histograma de colores únicos por imagen para medir la profundidad de bits efectiva.

**Ruido digital** (1d y 1f)
- Artefactos de compresión JPEG: la mayoría de los colores únicos de cada imagen son mezclas de bordes y ruido del JPEG, no datos.
- ΔE medio y píxeles que cambian de banda al recomprimir.

**Transformaciones geométricas** (partes 2 y 3)
- Espejado de los ojos izquierdos a derechos con transformaciones afines (`warpAffine`). Hay que espejar respecto del centro del mapa y no de la imagen: el círculo de Kaggle está corrido 1,6 px y eso solo ya delataba el ojo.
- Escalado a un formato común (círculo de 9 mm a 54 px/mm).
- Interpolación: vecino más cercano para los mapas de pseudocolor (no inventa colores que no son datos), contra área y bicúbica.

**Umbralización o binarización** (partes 1g, 2 y 3)
- Umbral binario y de Otsu para separar el disco con datos del fondo y aislar los dígitos impresos.

## Unidad 3. Filtros de imágenes

**Manipulación de histograma** (parte 3)
- Emparejamiento de histogramas por cuantiles entre los ojos normales de los dos datasets (mapeo por pool). Se compara contra el mapeo físico y se aparta 41 µm en paquimetría.
- Realce y contraste no se aplican a propósito: en pseudocolor, ecualizar o cambiar el contraste cambia el valor medido.

**Filtro de mediana y reducción de ruido**
- `medianBlur` para limpiar ruido en las máscaras y en la lectura de los números.

**Filtros y transformaciones de vecindad**
- Inpainting de Telea para rellenar donde estaban los rótulos del Orbscan en el campo completo (parte 2).
- Transformada de distancia para rellenar los píxeles sin color de paleta (números, líneas) con el color válido más cercano (parte 3, formato común).

**Filtros morfológicos**
- Apertura, cierre y dilatación para limpiar las máscaras de datos y de rótulos.

**Operaciones aritmético-lógicas**
- Máscaras para quitar los rótulos: en el Pentacam se pone en blanco todo lo que está fuera del círculo de 9 mm, y en el Orbscan se usa una plantilla de posiciones fijas.

## Unidad 4. Análisis espectral y de regiones

**Análisis espectral y Transformada de Fourier 2D**
- No se usa en el prototipo. El relevamiento de ideas propone dos aplicaciones (ver la última sección): sacar la grilla periódica del Orbscan con un filtro de muesca y el análisis armónico del mapa axial.

**Técnicas de segmentación** (parte 3)
- Segmentación por color: cada píxel se asigna a una banda de la paleta.
- Clustering con k-means en Lab para extraer la paleta del Pentacam, que por ser JPEG no tiene colores exactos.

**Extracción de regiones** (partes 2 y 3)
- Componentes conexas y contornos (`connectedComponentsWithStats`, `findContours`) para ubicar los recuadros con números y aislar cada dígito.
- Lector de dígitos por plantillas, comparados por vecino más cercano contra 52 números etiquetados a mano (36 de 52 exactos, 44 de 52 con hasta 10 µm de error).

**Preprocesamiento para aplicaciones de inteligencia artificial** (motivación de todo el TF)
- Los mapas alimentan la red neuronal del PFI (KERALYTIX), que detecta queratocono. Los rótulos pueden ser atajos (*shortcut learning*): la red aprende las marcas en vez de la córnea.
- Limpieza de rótulos (ejes, OD/OS, N/T) y espejado para que todos los ojos queden como derechos.
- Formato común para que un modelo entrenado con Orbscan pueda recibir mapas Pentacam.
- Evaluación del preprocesamiento: una regresión logística intenta adivinar si una imagen espejada era OD u OS, medida con AUC (0,5 es azar). Sirve para saber si los rótulos que quedan siguen delatando el ojo.

## Herramientas de apoyo que no están en el programa

- Correlación de Spearman para validar que el orden de la paleta sigue al espesor (ρ = 0,98 en Orbscan).
- Algoritmo EM simple para separar las dos escalas de color de la paquimetría de Kaggle.
- Validación por error medio contra los números impresos (15,5 µm en paquimetría, escala A, Test) y contra el espesor mínimo (16 a 20 µm).

## Temas que aparecen solo en el relevamiento de ideas

[relevamiento.md](relevamiento.md) propone otras ideas que el prototipo no implementa. Sirven si hay que extender el trabajo o justificar por qué no se usaron.

| Idea | Unidad |
|---|---|
| FFT 2D y filtro de muesca para sacar la grilla periódica del Orbscan | U4 |
| Análisis armónico de Fourier del axial en coordenadas polares (`warpPolar`) | U4 |
| Transformada de Hough para el anillo de la pupila y los círculos de zona (usada en [verificaciones/anillo_pupilar.py](verificaciones/anillo_pupilar.py), no en el notebook) | U4 |
| Polinomios de Zernike y momentos de Hu como descriptores de forma | U4 |
| Recuperar el color bajo los recuadros semitransparentes con `2·observado − 255` | U3 |
| Inpainting de Navier-Stokes e interpolación biarmónica, para comparar con Telea | U3 |
| Color Transfer de Reinhard en Lab como línea de base del cambio de color | U2 |
| Homografía para ubicar los mapas dentro del informe o de una foto | U2 |
| Registro por correlación de fase (`phaseCorrelate`) para comparar los dos ojos de un paciente | U4 |
| PSNR y SSIM para evaluar el inpainting con marcas sintéticas | U3 |
