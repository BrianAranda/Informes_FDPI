# Trabajo Final FPDI: ideas para los mapas corneales de KERALYTIX

Catálogo de ideas para elegir y repartir. Nada de lo que sigue está decidido. Cada idea dice qué técnica usa, qué se obtiene, cuánto cuesta y de qué depende. Entrega el **jueves 3 de diciembre**.

## 1. Contexto en cinco minutos

**KERALYTIX** (el PFI) ayuda a detectar queratocono, una enfermedad que adelgaza la córnea y la deforma en forma de cono. Recibe los mapas corneales que exporta el topógrafo y una red neuronal estima la probabilidad de queratocono.

**Los mapas** son imágenes en *pseudocolor*. El color no es una foto, codifica un número medido según una escala de colores. Hay cuatro por ojo.

| Mapa | Qué mide | Unidad |
|---|---|---|
| Axial | Curvatura de la córnea | dioptrías (D) |
| Elevación anterior y posterior | Altura respecto de una esfera de referencia (BFS) | µm |
| Paquimetría | Espesor de la córnea | µm |

**Los equipos.** El **Orbscan 3** combina una hendidura de luz que barre la córnea con un disco de Placido. El **Pentacam** usa una cámara de Scheimpflug que gira alrededor del ojo. Los dos exportan los mismos cuatro mapas, pero con otra escala de colores, otra disposición, otros rótulos y otra resolución.

**Los datos.**
- **CornOrb** (Zenodo, CC BY 4.0). 1.407 ojos de 744 pacientes, todos Orbscan, etiquetados normal o queratocono, con un CSV de variables clínicas. En local en `IC522 - Proyecto final integrador/Investigaciones/ORBSCAN_Dataset/`.
- **Dataset Pentacam de Kaggle.** Completar enlace, cantidad de imágenes, etiquetas y formato.
- Los dos ojos Pentacam de la demo del PFI (`web_demo/assets/mapas/`), de un paciente real.

![Orbscan normal y queratocono](evidencias/orbscan_normal_vs_qc.png)


*Pentacam. Otra paleta, otros rótulos, fondo gris y trama de puntos.*

**El problema.** Sobre el mapa hay muchas cosas que no son datos (números, grilla, anillos, grados, N y T, la pupila). La red puede aprender esas marcas en lugar de mirar la córnea, lo que se llama *shortcut learning* o atajo. Y el modelo se entrenó con Orbscan, pero en los centros de Misiones se usa Pentacam.

## 2. Datos útiles que ya se midieron

Sirven para cualquiera de las ideas. Están en `verificaciones/` y `evidencias/`.

- **Geometría Orbscan.** Los mapas cubren 10 × 10 mm. La grilla azul es de 1 mm, 54 px en axial y paquimetría (imágenes de 540 px) y 56 px en elevaciones (560 px). El Pentacam de la demo es un círculo de 9 mm a unos 32 px/mm, sacado de una página JPEG.
- **La escala Orbscan es fija.** El mismo color es siempre el mismo valor. En paquimetría son bandas de 20 µm, reconstruidas con el CSV (correlación 0,98). Las imágenes no traen la barra de colores.
- **Formato.** PNG RGB de 24 bits, pero con solo un par de decenas de colores de banda. El resto (4.000 a 10.000 colores por imagen) son mezclas del suavizado en los bordes.
- **Los números impresos son datos del CSV.** El número central de la paquimetría es el espesor central que se usó para etiquetar.
- **El círculo blanco de la pupila es un atajo.** Es más grande en queratoconos (3,5 contra 3,3 mm) y su tamaño solo separa las clases con AUC 0,63.
- **Los recuadros de los números son blanco al 50 %.** El color de abajo se recupera exacto con `2·observado − 255`.
- **En pseudocolor, cambiar el color cambia el dato.** Ecualizar, pasar a gris, interpolar bilineal sobre el color o mover brillo y matiz alteran el valor medido.

![Escala de paquimetría](evidencias/escala_paquimetria.png)

*Cada color del mapa de paquimetría Orbscan corresponde a un rango fijo de espesor.*

## 3. Idea 1. Adquisición de Pentacam y Orbscan

Parte más teórica, en la línea de la Unidad 1. Compara cómo se mide y cómo llega la imagen hasta nosotros en cada equipo.

| Subidea | Qué se hace | Técnicas | Esfuerzo |
|---|---|---|---|
| 1.a Principio de medición | Explicar hendidura + Placido contra Scheimpflug rotatorio, con un esquema de cada uno. Qué mide cada uno directamente y qué calcula | Teoría U1 | Bajo |
| 1.b Cadena de degradación | Medición → escala de colores → informe PDF → recorte → PNG. Dónde se pierde información en cada paso. Analogía RAW contra JPEG | Teoría U1, formatos | Bajo |
| 1.c Resolución | Comparar px/mm, tamaño del área medida y densidad de puntos de los dos datasets. Gráfico de barras o tabla | Medición sobre la grilla | Bajo |
| 1.d Profundidad de bits efectiva | Contenedor de 24 bits contra cantidad real de colores de banda. Histograma de colores únicos por imagen en cada dataset | Histogramas U1 y U2 | Bajo |
| 1.e Escalas de color | Graficar las dos paletas en Lab o HSV, ver si son monótonas en luminancia y por qué pasar a gris rompe el dato | Espacios de color y paletas U2 | Medio |
| 1.f Formato y compresión | PNG contra JPEG. Recomprimir mapas a distintas calidades y medir cuántos píxeles cambian de banda. Sale una recomendación de exportación | Formatos U1, ΔE | Medio |
| 1.g Calidad de la medición | Áreas sin datos (párpados), trama de puntos del Pentacam en zonas poco confiables. Medir qué fracción del mapa es dato real | Umbralización, máscaras | Bajo |

## 4. Idea 2. Pentacam ↔ Orbscan, o los dos a un formato común

Hacer que un mapa de un equipo se pueda comparar con el del otro. Hay que resolver la **forma** (escala, centro, recorte) y el **color** (paleta).

### Forma

| Subidea | Qué se hace | Técnicas | Esfuerzo |
|---|---|---|---|
| 2.a Normalización geométrica | Detectar el círculo y el centro de cada mapa, llevar todo a la misma escala en mm y al mismo tamaño en px | Hough, transformaciones geométricas U2, interpolación por vecino más cercano | Bajo a medio |
| 2.b Ubicar los mapas en el informe | Encontrar los cuatro mapas en la página o captura del Pentacam en forma automática | `matchTemplate`, ORB + homografía (Colab de PCB) | Medio |
| 2.c Lateralidad | Espejar los ojos izquierdos para que todos queden como derechos. Ver en qué cambia la convención N/T de cada equipo | Transformaciones geométricas | Bajo |

### Color, tres caminos posibles

| Subidea | Qué se hace | Ventaja | Problema |
|---|---|---|---|
| 2.d Transferencia ingenua | Emparejamiento de histogramas o Color Transfer de Reinhard (Lab) entre el pool de Pentacam y el de Orbscan | Ya está en los Colabs de la U2. Sirve de línea de base | No respeta que cada color es un valor. Mueve los datos |
| 2.e Por valor físico | Leer el valor con la paleta de origen y repintarlo con la paleta de destino | Conserva la medición | Hace falta conocer las dos paletas. La de Orbscan hay que reconstruirla (la de paquimetría ya está) |
| 2.f Formato común | Pasar los dos a una matriz de valores (µm o D), o a una paleta neutra común igual para ambos | Ninguno depende del otro, y sirve para equipos futuros | El modelo actual se entrenó con colores Orbscan |

### Usar el pool de imágenes de los dos datasets

Los datasets no tienen el mismo ojo medido con los dos equipos, así que el mapeo se arma por **poblaciones**.

| Subidea | Qué se hace | Técnicas |
|---|---|---|
| 2.g Paleta de cada equipo | Juntar todos los colores de un tipo de mapa en cada dataset, agruparlos (k-means en Lab) y ordenarlos por valor | Clustering de color (Colab "Espacios de color") |
| 2.h Mapeo por cuantiles | Para mapas equivalentes (por ejemplo paquimetría de ojos normales), igualar la distribución de valores de un equipo con la del otro | Emparejamiento de histogramas, pero sobre valores y no sobre color |
| 2.i Mapa promedio por equipo | Promediar los mapas normales de cada dataset ya normalizados y comparar los dos promedios. La diferencia muestra el sesgo de cada equipo | Promedios por píxel, diferencia de imágenes |
| 2.j Prueba de "se nota el equipo" | Un clasificador simple que intente adivinar de qué equipo viene cada mapa. Si después de mapear ya no puede, el mapeo funcionó | Descriptores U4, clasificador simple |

### Cuidados propios

- Las elevaciones dependen de la esfera de referencia, y cada equipo la ajusta distinto. Pentacam la imprime ("BFS=5.14 Float, Dia=8.00"), Orbscan no. Paquimetría y axial son más comparables.
- Puede haber diferencias sistemáticas reales entre equipos en el espesor medido. Igualar distribuciones también borra eso.
- Ver qué etiquetas trae el dataset de Kaggle. Si trae normal y queratocono, conviene mapear clase por clase.

## 5. Idea 3. Eliminación de rótulos y marcas

Sacar todo lo que no es dato para que el modelo no aprenda atajos.

**Qué hay que sacar.** En Orbscan: N y T, grados y marcas de la periferia, grilla azul, anillos grises, cruz y diagonales, números con recuadro, cuadro "K", punto amarillo, líneas de los meridianos, círculos de zona y el anillo de la pupila. En Pentacam además: título, "OD/OS", lupa de 9 mm, la grilla de 25 a 30 valores impresos y la trama de puntos.

| Subidea | Qué se hace | Técnicas | Esfuerzo |
|---|---|---|---|
| 3.a Máscara del área con datos | Separar el disco con datos del fondo y la periferia. Saca de una vez N, T y grados | Umbral, morfología (apertura, cierre), reconstrucción morfológica | Bajo |
| 3.b Detección por color | Una máscara por tipo de marca (azul, gris, negro, blanco, amarillo). Elegir el espacio de color con métricas de separabilidad, como en el Lab 1 | `inRange` en HSV o Lab, Fisher | Medio |
| 3.c Plantilla de marcas fijas | La grilla, los anillos y los grados están siempre en el mismo lugar. Mediana de cientos de mapas para obtener la plantilla | Diferencia contra referencia (Colab de PCB) | Bajo |
| 3.d Círculos y rectas | Anillo de la pupila, círculos de zona, meridianos | Transformada de Hough | Medio |
| 3.e Grilla por FFT | La grilla es periódica y deja picos en el espectro. Sacarlos con un filtro de muesca | FFT 2D U4 | Medio |
| 3.f Leer los números antes de borrarlos | Reconocer los dígitos impresos. Sirven para calibrar la escala de color y para comprobar que coinciden con el CSV | `matchTemplate` por dígito, MSER, Tesseract como comparación | Medio |
| 3.g Recuperar bajo los recuadros | Deshacer el blanco al 50 % | Operación por píxel U2 | Bajo |
| 3.h Rellenar lo tapado | Comparar inpainting de Telea y Navier-Stokes, convolución normalizada e interpolación biarmónica. Mejor sobre valores que sobre color | `cv2.inpaint`, filtros U3 | Medio |
| 3.i Evaluación sintética | Dibujar marcas sobre zonas limpias, borrarlas y comparar con el original | PSNR, SSIM (como el TP3) | Bajo |
| 3.j ¿Se fueron los atajos? | Medir cuánto predicen la etiqueta las marcas antes y después (tamaño de la pupila, números). Si se puede, reentrenar la red del PFI | AUC, Grad-CAM | Medio |

## 6. Idea 4. Más ideas

| Idea | Qué se hace | Técnicas | Esfuerzo | Le sirve a |
|---|---|---|---|---|
| 4.a Color → número | Convertir cada mapa en una matriz de µm o D y validarla contra el CSV (espesor central y mínimo) | Lab, color más cercano, CIEDE2000 | Medio | Ideas 2 y 3 |
| 4.b Análisis armónico de Fourier | Pasar el axial a polares (`cv2.warpPolar`) y hacer la FFT en cada anillo. Separa curvatura media, asimetría, astigmatismo e irregularidad. El astigmatismo se compara con el CSV | FFT y fase U4 | Medio | Clasificación interpretable |
| 4.c Zernike | Descomponer los mapas en polinomios de Zernike, la base estándar en oftalmología. El coma vertical sube en el queratocono | Extiende la FFT y los momentos de Hu (U4) | Medio | Clasificación interpretable |
| 4.d Índices clínicos desde la imagen | Índice I-S (curvatura inferior menos superior), ubicación y forma de la zona más curva, patrón de "pajarita" | Regiones, `regionprops`, momentos de Hu U4 | Medio | Explicabilidad |
| 4.e Atlas de ojos normales | Promedio y desvío por píxel de los normales. Cada ojo se muestra como "cuánto se aparta de lo normal" | Diferencia contra referencia (Colab de PCB) | Bajo a medio | Alternativa a Grad-CAM |
| 4.f Foto del informe | Leer los mapas desde una foto de la pantalla o del papel. Corregir perspectiva, color y moiré | Homografía, calibración de color con la barra, FFT | Alto | Uso real del producto |
| 4.g Aumento de datos con criterio | Medir qué cambia en el dato cada transformación (volteo, rotación, color) | Geometría, color | Bajo | Entrenamiento del PFI |
| 4.h Asimetría entre ojos | Comparar el ojo derecho con el izquierdo espejado del mismo paciente | Registro (`phaseCorrelate`), diferencia | Medio | Clasificación |
| 4.i Reconstrucción 3D | Superficie de la córnea a partir de la elevación y la esfera de referencia (ya hay una versión en la demo web) | Geometría | Medio | Visualización |

## 7. Cómo se conectan para repartir

Algunas ideas dependen de otras. Este cuadro sirve para armar bloques que cada uno pueda llevar en paralelo.

| Bloque | Ideas | Depende de | Unidades |
|---|---|---|---|
| Adquisición y formatos | 1.a a 1.g | Nada | U1, U2 |
| Limpieza | 3.a a 3.j | Nada (3.h y 3.j mejoran con 4.a) | U2, U3, U4 |
| Color y armonización | 4.a, 2.d a 2.j | 2.a para comparar mapas | U2 |
| Geometría | 2.a a 2.c | Nada | U2 |
| Análisis espectral y regiones | 4.b a 4.e | Mejor con 4.a y con mapas limpios | U4 |

Bloques que arrancan sin esperar a nadie: adquisición, limpieza y geometría. El de color conviene empezarlo temprano porque lo usan varios.

## 8. Dónde está cada cosa

| Qué | Dónde |
|---|---|
| Imágenes de CornOrb y CSV | `IC522 - Proyecto final integrador/Investigaciones/` (o Zenodo, record 20542091) |
| Notebook del modelo del PFI | `Trabajo Final Integrador/3. Codigo/02_Analisis_BackBone.ipynb` |
| Mapas Pentacam de la demo y su lectura manual | `web_demo/assets/mapas/` y `web_demo/_herramientas/preparar_assets.py` |
| Scripts de las mediciones | `verificaciones/anillo_pupilar.py` y `verificaciones/escala_paquimetria.py` |

Detalles: en el CSV el paciente `3E+132` es la carpeta `3E132`. Las coordenadas del punto más delgado están en mm desde el centro, con x a la derecha e y hacia arriba. El repo de informes es público, así que no se suben los mapas ni PDF del Pentacam de la demo (son de un paciente real) ni el ZIP de CornOrb.

## Referencias útiles

Citadas de memoria: verificar antes de usarlas en el informe.

[1] A. Telea, "An image inpainting technique based on the fast marching method," *J. Graph. Tools*, vol. 9, no. 1, pp. 23–34, 2004.

[2] M. Bertalmío, A. L. Bertozzi, and G. Sapiro, "Navier-Stokes, fluid dynamics, and image and video inpainting," in *Proc. IEEE CVPR*, 2001, pp. I-355–I-362.

[3] R. O. Duda and P. E. Hart, "Use of the Hough transformation to detect lines and curves in pictures," *Commun. ACM*, vol. 15, no. 1, pp. 11–15, 1972.

[4] G. Sharma, W. Wu, and E. N. Dalal, "The CIEDE2000 color-difference formula: Implementation notes, supplementary test data, and mathematical observations," *Color Res. Appl.*, vol. 30, no. 1, pp. 21–30, 2005.

[5] J. Poco, A. Mayhua, and J. Heer, "Extracting and retargeting color mappings from bitmap images of visualizations," *IEEE Trans. Vis. Comput. Graph.*, vol. 24, no. 1, pp. 637–646, 2018. (Justo el problema de leer y cambiar la paleta de una imagen.)

[6] T. Oshika et al., "Quantitative evaluation of irregular astigmatism by Fourier series harmonic analysis of videokeratography data," *Invest. Ophthalmol. Vis. Sci.*, vol. 39, no. 5, pp. 705–709, 1998.

[7] L. N. Thibos, R. A. Applegate, J. T. Schwiegerling, and R. Webb, "Standards for reporting the optical aberrations of eyes," *J. Refract. Surg.*, vol. 18, no. 5, pp. S652–S660, 2002.

[8] R. Geirhos et al., "Shortcut learning in deep neural networks," *Nat. Mach. Intell.*, vol. 2, pp. 665–673, 2020.

## Anexo. Más figuras

Axial ordenado por curvatura máxima y paquimetría ordenada por espesor mínimo. El color avanza siempre igual, por eso la escala es fija.

![Axial por Kmax](evidencias/axial_por_kmax.png)

![Paquimetría por espesor](evidencias/paquimetria_por_espesor.png)

Recuadros semitransparentes de los números.

![Recuadros semitransparentes](evidencias/recuadros_semitransparentes.png)

Anillo de la pupila detectado con Hough, de menor a mayor.

![Anillo pupilar](evidencias/anillo_pupilar.png)
