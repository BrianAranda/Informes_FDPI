# Plan del prototipo del TF (FPDI)

Prototipo descartable para responder tres preguntas antes de la presentación del 3 de diciembre. Lo que se valide pasa después al notebook definitivo del repo Informes.

- Notebook: `../code/tf/prototipo_tf.ipynb`
- Figuras: `figuras/`
- Resultados: `resultados.md`

## Preguntas que responde

1. **Adquisición (1a a 1g).** ¿En qué se diferencian Orbscan y Pentacam desde que miden hasta que llega la imagen? ¿Qué se pierde en el camino?
2. **Rotulado.** ¿Qué rótulos hay, qué significa cada uno y cómo se sacan los que decidimos sacar (ejes, OD/OI, N/T) junto con el espejado?
    - Plantear Hipotesis de que rotulos cesgan al modelo, mostrar evidencia de ello.
    - Sugerir una solución
    - Eliminar dichos rótulos
3. **Mapeo de pseudocolor.** ¿Se puede pasar un mapa Pentacam a la paleta Orbscan conservando el valor medido? ¿Cómo se vinculan los colores de los dos equipos?
    - Plantear un mapeo y que valores o rangos de pseudocolor implica en el origen y destino
    - Validar que el mapeo funciona
        - Comparar la inferencia del modelo con X numero de imagenes de pentacam pasadas a Orbscam
        - Hacer una matriz de confusión y sacar datos de los resultados
        - Mostrar errores y puntos débiles si los hubo (mapas de calor)

## Datos

| Dataset | Equipo | Qué tiene | Calibración disponible |
|---|---|---|---|
| CornOrb (Zenodo) | Orbscan 3 | 1.407 ojos, 4 mapas PNG de 540 o 560 px, CSV clínico | Espesor central, mínimo y su ubicación (CSV) |
| Keratoconus Detection (Kaggle, elmehdi12) | Pentacam | 573 casos (normal, sospechoso, queratocono), 7 mapas JPEG de 224 px | Números impresos en el mapa de espesor |

Mapas equivalentes: Axial ↔ `Sag_A`, Elevación anterior ↔ `Elv_A`, Elevación posterior ↔ `Elv_P`, Paquimetría ↔ `CT_A`. Los mapas `EC_A`, `EC_P` y `Sag_P` del Pentacam no tienen par en el Orbscan.

## Pasos

### 1. Adquisición
- 1a y 1b, cómo mide cada equipo (hendidura y Placido contra Scheimpflug rotatoria), sus ventajas y desventajas y el esquema de la cadena hasta el archivo.
- 1c, resolución medida (px/mm, campo, tamaño en memoria y en disco).
- 1d, profundidad de bits efectiva (colores únicos contra colores de paleta).
- 1e, las paletas en Lab y lo que pasa al pasarlas a gris.
- 1f, recompresión JPEG de mapas Orbscan y calidad JPEG estimada de Kaggle.
- 1g, fracción del círculo de 9 mm con datos válidos.

### 2. Rotulado
- Catálogo de rótulos de cada equipo y qué significa cada uno, con una figura señalada.
- Hipótesis: OD/OS, N/T y los grados del borde sesgan al modelo.
- Evidencia con el modelo del PFI (ResNet50 TL, fusión de 4 mapas, pesos de `02_backbone_v2`), sin reentrenar:
    - 20 ojos de test de CornOrb (10 sanos y 10 queratoconos) con el mismo preprocesamiento del entrenamiento (T/N tapadas y OS espejados).
    - Grad-CAM de los 4 mapas, buscando al menos 2 casos con calor sobre los rótulos, y fracción del calor que cae sobre ellos.
    - Prueba de oclusión: probabilidad de queratocono con rótulos y sin ellos.
    - T/N ya estaban tapadas al entrenar, así que su sesgo se argumenta con el experimento de lateralidad y no con este modelo.
- Solución: detección automática de los rótulos (posición fija en cada software y componentes conexas fuera del disco con dato) y eliminación poniendo en blanco todo lo que queda fuera del círculo de 9 mm, ubicado en cada imagen. Sin inpainting y sin espejado.
- Los números internos, si aparecen en la explicabilidad, quedan como hallazgo y propuesta, sin borrarlos.
- Eliminar los rótulos y mostrar el antes y el después de 3 imágenes por equipo.

### 3. Mapeo Pentacam → Orbscan
- Extraer la paleta de cada equipo del pool de imágenes (k-means en Lab) y ordenarla por vecindad espacial de los colores.
- Calibrar la paquimetría Orbscan con el CSV y la del Pentacam con los números impresos (lectura por plantillas).
- Mapeo físico (color Pentacam → µm → color Orbscan) y mapeo por pool (igualar distribuciones de normales). Compararlos en paquimetría.
- Indicar qué valores o rangos de cada paleta implica el mapeo, en el origen y en el destino.
- Aplicar a los cuatro mapas equivalentes y armar el formato común.
- Figuras pedidas: vínculos entre colores, color contra espesor para cada equipo y con la paleta final.
- Validación con el modelo del PFI:
    - 20 casos del Independent Test Set de Kaggle (10 normales y 10 queratoconos, sorteo con semilla 42), con los 4 mapas convertidos y los OS espejados.
    - Inferencia con la fusión y el umbral τ calibrado en validación, matriz de confusión, sensibilidad y especificidad.
    - Comparación contra el Pentacam sin convertir (crudo y solo sin rótulos), para separar el efecto de los rótulos del de la paleta.
    - Grad-CAM de los errores y de los puntos débiles.

## Decisiones del 2 de diciembre

- Modelo: ResNet50 TL con fusión de 4 mapas, el elegido en el informe del PFI.
- El espejado se aplica solo para inferir con el modelo del PFI, que se entrenó así. La propuesta de preprocesamiento no espeja.
- Validación con 20 imágenes por equipo, 10 de cada clase.
- No se agrega análisis espectral (FFT 2D). La tabla de unidades lo indica como tema no abordado.
- El informe va en la rama `tf` de este repositorio, sin commit.
- Pendiente de validar por el grupo: el modelo del PFI depende de las marcas internas del Orbscan (con el Orbscan limpio cae a AUC 0,77), así que no sirve para juzgar el mapeo. Se sumó un experimento aparte que reentrena solo la última capa sobre el formato común limpio (`code/tf/exp_formato_comun.py`). Va marcado en el informe como separado de la evaluación sin reentrenar.

## Formato común propuesto

Paleta Orbscan, ojo derecho, círculo de 9 mm (lo que cubre el Pentacam), 54 px/mm, fondo blanco y sin ejes, OD/OI ni N/T.

## Supuestos para discutir con /grill-me

- "Ejes" se toma como la escala angular (grados y marcas del borde). La cruz y las diagonales internas del Orbscan quedan, igual que la grilla.
- Cortar el Orbscan al círculo de 9 mm saca sus rótulos sin inpainting, pero pierde la periferia. La alternativa es borrar rótulos en el campo completo con plantilla + inpainting.
- El mapeo por pool supone que los normales de Argelia (CornOrb) y los de Kaggle tienen distribuciones parecidas.
- Las elevaciones dependen de la esfera de referencia de cada equipo. El mapeo por pool solo iguala el orden de los colores, no corrige eso.
- El anillo de la pupila se dejó como no relevante, aunque su tamaño ya mostró AUC 0,63 con la etiqueta.
