# Plan del prototipo del TF (FPDI)

Prototipo descartable para responder tres preguntas antes de la presentación del 3 de diciembre. Lo que se valide pasa después al notebook definitivo del repo Informes.

- Notebook: `../code/tf/prototipo_tf.ipynb`
- Figuras: `figuras/`
- Resultados: `resultados.md`

## Preguntas que responde

1. **Adquisición (1a a 1g).** ¿En qué se diferencian Orbscan y Pentacam desde que miden hasta que llega la imagen? ¿Qué se pierde en el camino?
2. **Rotulado.** ¿Qué rótulos hay, qué significa cada uno y cómo se sacan los que decidimos sacar (ejes, OD/OI, N/T) junto con el espejado?
3. **Mapeo de pseudocolor.** ¿Se puede pasar un mapa Pentacam a la paleta Orbscan conservando el valor medido? ¿Cómo se vinculan los colores de los dos equipos?

## Datos

| Dataset | Equipo | Qué tiene | Calibración disponible |
|---|---|---|---|
| CornOrb (Zenodo) | Orbscan 3 | 1.407 ojos, 4 mapas PNG de 540 o 560 px, CSV clínico | Espesor central, mínimo y su ubicación (CSV) |
| Keratoconus Detection (Kaggle, elmehdi12) | Pentacam | 573 casos (normal, sospechoso, queratocono), 7 mapas JPEG de 224 px | Números impresos en el mapa de espesor |

Mapas equivalentes: Axial ↔ `Sag_A`, Elevación anterior ↔ `Elv_A`, Elevación posterior ↔ `Elv_P`, Paquimetría ↔ `CT_A`. Los mapas `EC_A`, `EC_P` y `Sag_P` del Pentacam no tienen par en el Orbscan.

## Pasos

### 1. Adquisición
- 1a y 1b, teoría y esquema de la cadena de cada equipo.
- 1c, resolución medida (px/mm, campo, tamaño en memoria y en disco).
- 1d, profundidad de bits efectiva (colores únicos contra colores de paleta).
- 1e, las paletas en Lab y lo que pasa al pasarlas a gris.
- 1f, recompresión JPEG de mapas Orbscan y calidad JPEG estimada de Kaggle.
- 1g, fracción del círculo de 9 mm con datos válidos.

### 2. Rotulado
- Catálogo de rótulos de cada equipo, con una figura señalada.
- Quitar ejes (grados y marcas), OD/OI y N/T, y espejar los OS a OD.
- Figura antes y después.

### 3. Mapeo Pentacam → Orbscan
- Extraer la paleta de cada equipo del pool de imágenes (k-means en Lab) y ordenarla por vecindad espacial de los colores.
- Calibrar la paquimetría Orbscan con el CSV y la del Pentacam con los números impresos (lectura por plantillas).
- Mapeo físico (color Pentacam → µm → color Orbscan) y mapeo por pool (igualar distribuciones de normales). Compararlos en paquimetría.
- Aplicar a los cuatro mapas equivalentes y armar el formato común.
- Figuras pedidas: vínculos entre colores, color contra espesor para cada equipo y con la paleta final.

## Formato común propuesto

Paleta Orbscan, ojo derecho, círculo de 9 mm (lo que cubre el Pentacam), 54 px/mm, fondo blanco y sin ejes, OD/OI ni N/T.

## Supuestos para discutir con /grill-me

- "Ejes" se toma como la escala angular (grados y marcas del borde). La cruz y las diagonales internas del Orbscan quedan, igual que la grilla.
- Cortar el Orbscan al círculo de 9 mm saca sus rótulos sin inpainting, pero pierde la periferia. La alternativa es borrar rótulos en el campo completo con plantilla + inpainting.
- El mapeo por pool supone que los normales de Argelia (CornOrb) y los de Kaggle tienen distribuciones parecidas.
- Las elevaciones dependen de la esfera de referencia de cada equipo. El mapeo por pool solo iguala el orden de los colores, no corrige eso.
- El anillo de la pupila se dejó como no relevante, aunque su tamaño ya mostró AUC 0,63 con la etiqueta.
