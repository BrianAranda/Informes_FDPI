# Resultados del prototipo del TF (FPDI)

Prototipo descartable que responde las preguntas de [plan.md](plan.md), como base para discutir y armar la presentación del 3 de diciembre.

- Notebook: [../code/tf/prototipo_tf.ipynb](../code/tf/prototipo_tf.ipynb), ejecutado completo con el kernel local y sin errores.
- Figuras: `figuras/`.
- Datos: CornOrb (Orbscan 3, 1.407 ojos de 744 pacientes, con CSV clínico) y Keratoconus Detection de Kaggle (Pentacam, 573 casos normales, sospechosos y queratoconos, 7 mapas JPEG de 224 px por caso).

## Resumen

1. **Kaggle no es homogéneo.** La paquimetría usa dos escalas de color distintas (A en 318 imágenes y B en 48), y la B está en el 27 % de Test contra el 7 % de Train. Los mapas sagitales también mezclan pantallas distintas del Pentacam.
2. **Las paletas se reconstruyen sin barra de colores.** Se ordenan por qué colores aparecen pegados en el mapa. En Orbscan ese orden coincide con el espesor del CSV (ρ = 0,98) y las bandas son de 21 µm.
3. **La paquimetría Pentacam se calibra con los números impresos.** Con un lector propio por plantillas, el mapeo Pentacam → Orbscan por valor físico se aparta 15,5 µm en promedio del número impreso (Test, escala A). El espesor mínimo del mapa convertido se aparta 20 µm.
4. **El mapeo por pool de imágenes no es confiable.** En paquimetría se aparta 41 µm en promedio del mapeo físico. En axial y elevaciones es lo único posible por ahora, así que esas conversiones son ilustrativas.
5. **Sacar ejes, OD/OS y N/T no alcanza para ocultar el espejado.** Los números y letras de adentro del mapa también quedan invertidos.
6. **Hay que espejar respecto del centro del mapa.** En Kaggle el círculo está corrido 1,6 px del centro de la imagen. Espejar respecto de la imagen corre el borde 3 px, y eso solo ya delataba el ojo (AUC 1,0).
7. **La adquisición deja muy distinta resolución.** Orbscan tiene unos 6 veces más píxeles en el círculo de 9 mm que Kaggle, y Kaggle además es JPEG de calidad 75 con el color submuestreado.

## 1. Adquisición

### 1a. Principio de medición

El Orbscan barre la córnea con 40 hendiduras de luz verticales (20 desde cada lado) y suma un disco de Placido para la curvatura anterior. El Pentacam fotografía 25 cortes radiales con una cámara de Scheimpflug que gira. El muestreo del Orbscan es parejo en todo el campo. El del Pentacam es denso en el centro y ralo en la periferia, porque los meridianos se separan. Las cantidades de cortes son de la bibliografía y hay que verificarlas antes de citarlas.

![Muestreo de cada equipo](figuras/1a_muestreo.png)

### 1b. Cadena de degradación

Desde la medición en coma flotante hasta el archivo pasan una escala de colores, un informe o pantalla, un recorte y un formato de imagen. Cada paso pierde información y ninguno se puede deshacer del todo.

![Cadena de degradación](figuras/1b_cadena.png)

### 1c. Resolución

| | Orbscan (PNG) | Pentacam Kaggle (JPEG) |
|---|---|---|
| Píxeles por mm | 54 a 56 | 22 a 24 |
| µm por píxel | 18 | 42 a 46 |
| Campo | 10 × 10 mm | círculo de 9 mm |
| Píxeles dentro del círculo de 9 mm | 184.000 a 200.000 | 30.000 a 36.000 |
| Tamaño en disco | 97 a 132 KB | 11 a 13 KB |
| Tamaño en memoria | 854 a 919 KB | 147 KB |

Cada mapa del Pentacam tiene su propia escala dentro del recorte de 224 px (la paquimetría ocupa menos que las elevaciones), aunque todos muestran 9 mm.

![Resolución](figuras/1c_resolucion.png)

### 1d. Profundidad de bits efectiva

Los dos formatos guardan 24 bits por píxel, pero el dato real son las bandas de la escala de colores. La mediana de colores únicos por imagen es de 6.382 en Orbscan y de 26.824 en Kaggle. Casi todos son mezclas de los bordes y ruido del JPEG. Las paletas reconstruidas tienen entre 24 y 40 colores, o sea entre 4,6 y 5,3 bits efectivos.

![Bits efectivos](figuras/1d_bits.png)

### 1e. Escalas de color

La luminancia de las dos paletas sube y baja (rojo oscuro, amarillo claro, azul oscuro). Por eso pasar un mapa a gris junta valores distintos en el mismo gris. Hay 2 pares de colores Orbscan y 8 pares Pentacam, separados por más de un tercio de la paleta, que caen en el mismo gris (±3).

![Luminancia de las paletas](figuras/1e_luminancia.png)

### 1f. Formato y compresión

Las imágenes de Kaggle son JPEG con calidad estimada 75 y croma submuestreado 4:2:0. Si se recomprime un mapa Orbscan como JPEG, cambia de banda una parte de los píxeles de dato.

| Calidad JPEG | Píxeles que cambian de banda | ΔE medio | Tamaño relativo al PNG |
|---|---|---|---|
| 95 | 4,2 % | 3,7 | 1,01 |
| 85 | 5,6 % | 4,7 | 0,63 |
| 75 | 7,4 % | 5,5 | 0,49 |
| 50 | 11,1 % | 6,9 | 0,34 |
| 25 | 14,3 % | 8,3 | 0,23 |

Para el producto conviene pedir la exportación en PNG o PDF y no en JPEG.

![Efecto del JPEG](figuras/1f_jpeg.png)

### 1g. Calidad de la medición

Fracción del círculo de 9 mm sin dato (promedio). En el Orbscan, el axial cubre mucho menos que los demás porque sale del disco de Placido. El Pentacam completa todo el círculo y marca con una trama de puntos las zonas poco confiables.

| Mapa | Orbscan | Pentacam |
|---|---|---|
| Axial | 36,2 % | 0,0 % |
| Elevación anterior | 2,7 % | 0,3 % |
| Elevación posterior | 8,7 % | 0,0 % |
| Paquimetría | 8,8 % | 0,0 % |

![Área sin dato](figuras/1g_sin_dato.png)

## 2. Rotulado

**Qué es un rótulo.** Todo lo que el software dibuja sobre el mapa o alrededor y que no es la medición, como texto, números, marcas, líneas y símbolos. La tabla completa de qué significa cada uno está en el notebook (sección 2).

**Qué se sacó.** El formato común tiene que ser igual para los dos equipos, así que en él se saca todo lo que no es banda de color: grados y marcas del borde, OD/OS, N/T, grilla, anillos, cruz, diagonales, números y la K. Después se espejan los OS a OD.

- En el Pentacam, los grados, OD/OS, N/T y la lupa están fuera del círculo de 9 mm y se ponen en blanco. Las marcas de adentro se rellenan con el color de paleta más cercano al convertir.
- En el Orbscan, la norma es `orbscan_limpio`. Cada píxel toma su banda de color, la grilla, los anillos, los números y las marcas toman la banda vecina, y solo las zonas blancas de más de 0,3 mm quedan como huecos sin dato.
- Como alternativa para trabajar solo con Orbscan queda el campo completo, donde se borran los grados, las marcas del borde y N/T con una plantilla de posiciones fijas e inpainting de Telea.

![Rótulos de cada equipo](figuras/2_rotulos.png)

![Limpieza y espejado](figuras/2_limpieza_espejado.png)

**¿Los rótulos delatan el ojo?** Una regresión logística intenta adivinar si una imagen ya espejada era OD u OS (AUC de 0,5 es azar).

| Equipo y mapa | Solo espejado | Sin grados, OD/OS ni N/T | Formato común (sin marcas)* |
|---|---|---|---|
| Orbscan, paquimetría | 0,99 | 1,00 | 0,67 |
| Orbscan, elevación anterior | 0,98 | 1,00 | 0,48 |
| Pentacam, paquimetría | 1,00 | 0,74 | 0,73 |
| Pentacam, elevación anterior | 1,00 | 0,96 | 0,77 |

\* Valores de la corrida anterior, en la que se rellenaba todo el texto interno sin separar los huecos sin dato. Se actualizan al volver a correr el notebook con `orbscan_limpio`.

- Sacar solo los grados, OD/OS y N/T deja el ojo casi igual de visible. Lo que sigue delatando son los números y las letras internas (la "K" del Orbscan, los valores del Pentacam), que quedan invertidos al espejar.
- Con el formato común sin marcas, el Orbscan cae a 0,48 a 0,67 y el Pentacam queda en 0,73 a 0,77. Falta ver si eso es anatomía o algún resto del procesamiento.
- La lateralidad solo es un atajo si está relacionada con la etiqueta. En CornOrb los ojos están balanceados y los dos ojos de un paciente tienen la misma etiqueta, así que el riesgo es bajo. Igual conviene decidirlo con este resultado.

## 3. Mapeo de pseudocolor Pentacam → Orbscan

### Paletas

Las paletas se extraen de los propios mapas, con colores exactos en Orbscan (PNG) y con k-means en Lab en Pentacam (JPEG). Se ordenan por vecindad, porque dos colores que aparecen pegados en el mapa son valores vecinos. Paquimetría y axial del Orbscan usan la misma familia de colores. Las dos elevaciones comparten otra, con un único verde para el cero.

![Paletas](figuras/paletas.png)

### Calibración de la paquimetría

**Orbscan**, con el CSV. Se toma el color en el punto más delgado y en el centro de cada ojo (2.786 muestras). El orden de la paleta sigue al espesor con ρ = 0,98 y las bandas miden 21 µm. Están calibradas de 322 a 616 µm. Fuera de ese rango se extrapola con el paso típico.

![Escala Orbscan](figuras/3_escala_orbscan.png)

**Pentacam**, con los números impresos. Kaggle no trae CSV, así que se leen los números de los recuadros con un lector propio. El lector ubica los recuadros, aísla los dígitos y los compara por vecino más cercano con 52 números etiquetados a mano. Acierta 36 de 52 números exactos y 44 de 52 con un error de hasta 10 µm. Se usan solo las imágenes en las que los valores crecen desde el punto más delgado (366 de 545).

Con esas lecturas aparecieron dos escalas. Se separaron con un EM simple, que manda cada imagen a la escala que mejor predice sus números a partir del color. Dentro de cada escala, el color predice el número con un error mediano de 3,5 µm (A) y 4,8 µm (B).

![Las dos escalas de Kaggle](figuras/0_escalas_pentacam.png)

| Escala | Imágenes | Train | Test | ρ (orden de la paleta contra espesor) |
|---|---|---|---|---|
| A | 318 | 241 | 77 | 0,94 |
| B | 48 | 19 | 29 | 0,93 |

![Escala Pentacam A](figuras/3_escala_pentacam_A.png)

![Escala Pentacam B](figuras/3_escala_pentacam_B.png)

### Vínculos entre colores y paleta final

Cada color Pentacam pasa a µm con la calibración de su escala y toma la banda Orbscan con el valor más cercano. Los colores fuera del rango Orbscan se saturan en el extremo, como hace el propio equipo.

![Vínculos de paquimetría](figuras/3_vinculos_paquimetria.png)

![Orbscan, Pentacam y Pentacam con la paleta final](figuras/3_escalas_tres.png)

![Paleta final para las dos escalas](figuras/3_escala_final.png)

### Validación

| Prueba | n | Error medio |
|---|---|---|
| Número impreso contra el valor del color Pentacam (escala A, Test) | 234 | 14,3 µm |
| Número impreso contra el valor de la banda Orbscan asignada (escala A, Test) | 234 | 15,5 µm (p90 34,7 µm) |
| Mínimo impreso contra mínimo del mapa convertido, escala A | 275 | 20,1 µm (sesgo −3,0 µm) |
| Mínimo impreso contra mínimo del mapa convertido, escala B | 40 | 16,1 µm (sesgo +4,8 µm) |

La banda Orbscan mide 21 µm, así que la cuantización sola ya aporta unos 6 µm de error. Para elegir la escala de una imagen nueva alcanza con ver qué paleta explica más píxeles, y coincide con el EM en el 97 % de los casos.

![Validación](figuras/3_validacion.png)

![Espesor mínimo](figuras/3_minimos.png)

### Mapeo por pool de imágenes

Para axial y elevaciones no hay números en recuadros, así que se igualan las distribuciones de colores de los ojos normales de los dos datasets (por cuantiles). En paquimetría, donde se puede comparar, coincide con el mapeo físico en el 10 % de los colores, queda a una banda o menos en el 32 % y se aparta 41 µm en promedio. Las poblaciones no son iguales (Argelia contra la de Kaggle) y el área que cubre cada equipo tampoco.

![Vínculos de los cuatro mapas](figuras/3_vinculos_todos.png)

### Formato común

Paleta Orbscan, ojo derecho, círculo de 9 mm, 54 px/mm y fondo blanco. En el Pentacam, los píxeles sin color de paleta (números, círculos, líneas finas) se rellenan con el color etiquetado más cercano. En el Orbscan se usa `orbscan_limpio`, que saca la grilla, los anillos, los números y las marcas de la misma forma, así que los dos equipos quedan en exactamente el mismo formato.

![Ejemplos de conversión](figuras/3_ejemplos_conversion.png)

![Comparación con Orbscan](figuras/3_comparacion_formato_comun.png)

## Para discutir (con /grill-me)

1. **¿Qué hacemos con el texto interno en el campo completo?** En el formato común ya se saca con `orbscan_limpio`. En el campo completo, sacar los grados, OD/OS y N/T no oculta el espejado. ¿Se borran también los números internos, se deja de espejar, o se acepta porque la lateralidad no está relacionada con la etiqueta?
2. **~~¿Formato común con o sin marcas?~~ Decidido: sin marcas.** El formato común es común a los dos equipos, así que `orbscan_limpio` es la norma. Con marcas, el Orbscan se distinguía del Pentacam convertido solo por la grilla y los números.
3. **Recortar a 9 mm o inpainting.** El recorte pierde la periferia del Orbscan (hasta 10 mm). El inpainting inventa colores en la zona de los grados.
4. **Axial y elevaciones.** El mapeo por pool se aparta 41 µm en paquimetría. ¿Se presentan igual, como ilustrativos, o se intenta leer también sus números impresos (sin recuadro)?
5. **Las dos escalas de Kaggle.** ¿Se dice en la presentación que Test tiene otra proporción de escalas que Train? Afecta a cualquiera que use ese dataset para entrenar y evaluar.
6. **Elevaciones y esfera de referencia.** Cada equipo usa otra esfera. Igualar colores no corrige eso.
7. **El anillo de la pupila** se dejó como no relevante, aunque su tamaño separa las clases con AUC 0,63.

## Limitaciones

- El lector de números se armó con 52 números etiquetados a mano. Los errores grandes se filtran con el control de valores crecientes, pero quedan errores chicos.
- La escala B tiene pocas imágenes (48) y se calibró con todas, sin validación independiente.
- Las bandas Orbscan por encima de 616 µm y por debajo de 322 µm están extrapoladas.
- El mapa sagital de Kaggle mezcla pantallas y escalas que no se separaron.
- En el Pentacam convertido quedan restos chicos de las líneas de color (puntos o rayas cortas azules donde la línea cruza un recuadro).
- Las cantidades de cortes y puntos de cada equipo (1a) son de la bibliografía y no se verificaron.

## Cómo repetir

Abrir `code/tf/prototipo_tf.ipynb` en VS Code y ejecutar todo, o desde `code/tf/`:

```bash
python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=3000 prototipo_tf.ipynb
```

La primera vez descarga solo los datos en `code/tf/datos/`, que git ignora. CornOrb viene de Zenodo (unos 680 MB) y el dataset de Kaggle del Drive del grupo (50 MB), y los dos se verifican con md5. Hace falta `pip install gdown`. Después tarda unos 15 minutos. Las etiquetas del lector de números están en `code/tf/etiquetas_ocr.csv` y las figuras se guardan en `docs/figuras/`.
