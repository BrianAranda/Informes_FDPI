# Resumen: problemas y siguientes pasos

## Estado al 3 de diciembre (entrega)

- **Informe** (`01_informe_explicativo/`, `latexmk`): 33 páginas. Se recortó la tabla de diagnóstico de huecos y JPEG de la Parte 3 (queda en una frase), se aclaró que la fusión usa τ = 0,641 y cada mapa su propio umbral, y se unificó el criterio de las marcas internas: la Parte 2 solo borra lo de afuera del círculo y la Parte 3 rellena las de adentro solo para el formato común.
- **Presentación** (`02_presentacion/`, `latexmk`): variante de preguntas, 22 diapositivas más 2 de respaldo. Cada diapositiva lleva una etiqueta con el tema de la materia que aplica.
- **Decisiones tomadas** (las preguntas de abajo quedaron así): la propuesta no espeja; los números internos quedan como hallazgo abierto; el formato común recorta a 9 mm sin inpainting; axial y elevaciones se presentan como conversión por *pool* no validada; las dos escalas de Kaggle se presentan como hallazgo.
- Lo de abajo es el estado del 29 de noviembre y queda como registro.

---

Estado del TF de FPDI al 29 de noviembre. Entrega y presentación el jueves 3 de diciembre. El detalle de cada número está en [resultados.md](resultados.md) y el código en [../code/tf/prototipo_tf.ipynb](../code/tf/prototipo_tf.ipynb).

## Qué ya funciona

- Adquisición (1a a 1g) medida sobre los dos datasets, con figuras listas.
- Quitar ejes, OD/OS y N/T y espejar los ojos izquierdos.
- Paletas de los dos equipos reconstruidas sin barra de colores.
- Paquimetría Pentacam → Orbscan por valor físico, con un error de 15,5 µm contra los números impresos.
- Las figuras pedidas (vínculos entre colores, color contra espesor de cada equipo y con la paleta final).

## Problemas

### Del rotulado

1. **Sacar ejes, OD/OS y N/T no oculta el espejado.** Los números y letras de adentro del mapa quedan invertidos y delatan el ojo (AUC 0,74 a 1,0). La decisión de que el resto de los rótulos "no es relevante" no se sostiene si se espeja.
2. **En el Pentacam queda algo que delata el ojo aunque se saque todo el texto** (AUC 0,73 a 0,77). No se sabe si es anatomía o un resto del procesamiento.
3. **El formato común no es parejo.** El Pentacam convertido queda limpio y el Orbscan conserva grilla, anillos y números. Esa diferencia ya alcanza para saber de qué equipo viene cada mapa.

### Del mapeo

4. **Kaggle mezcla escalas de color.** La paquimetría tiene dos (A y B) y la B pesa 27 % en Test y 7 % en Train. Los sagitales mezclan pantallas distintas y no se separaron.
5. **Axial y elevaciones no están validados.** Se convirtieron igualando distribuciones de ojos normales (pool), y ese método se aparta 41 µm en paquimetría, donde se pudo comparar.
6. **Las elevaciones usan esferas de referencia distintas** en cada equipo. Cambiar la paleta no corrige eso.
7. **La escala B del Pentacam tiene pocas imágenes** (48) y se calibró con todas, sin validación independiente.
8. **La paleta Orbscan está calibrada solo entre 322 y 616 µm.** Afuera se extrapola con el paso de 21 µm.

### Menores

9. El lector de números acierta 36 de 52 exactos (44 de 52 con hasta 10 µm de error). Los errores grandes se filtran, pero quedan errores chicos.
10. Quedan restos chicos de las líneas de color en el Pentacam convertido.
11. Las cantidades de cortes y puntos de cada equipo (1a) y las referencias están citadas de memoria y no se verificaron.

## Siguientes pasos

### Antes de armar la presentación (hoy y mañana)

1. **Discutir con Fabricio las decisiones abiertas**, con `/grill-me` sobre la sección "Para discutir" de resultados.md. Las que más pesan son tres:
   - Qué hacer con el texto interno. Se puede borrar también, no espejar, o aceptarlo porque la lateralidad no está relacionada con la etiqueta.
   - Si el formato común lleva o no las marcas del Orbscan.
   - Si se recorta a 9 mm o se usa inpainting en el campo completo.
2. **Decidir cómo se presentan axial y elevaciones**: como conversión ilustrativa con la advertencia del pool, o solo paquimetría.
3. **Verificar las referencias y los datos de 1a** que se van a citar.

### Para la presentación (1 y 2 de diciembre)

4. **Armar el guion en tres partes** (adquisición, rotulado, mapeo) con las figuras de `figuras/`. Conviene abrir con el hallazgo de las dos escalas de Kaggle y cerrar con la validación de 15,5 µm.
5. **Dejar en una diapositiva los problemas abiertos** (1 a 6), presentados como hallazgos y no como errores.
6. **Pasar el notebook al repo Informes** (rama nueva, por ejemplo `tf`), sin los datos ni las imágenes del Pentacam, porque el repo es público. El commit lo hacés vos.

### Después del 3 de diciembre (para el PFI)

7. Separar las escalas de los sagitales y las elevaciones de Kaggle, leyendo sus números impresos (no tienen recuadro, así que hace falta otro lector).
8. Probar si el modelo del PFI cambia su AUC con los mapas limpios y espejados, para saber si la lateralidad es un atajo real.
9. Corregir la esfera de referencia de las elevaciones antes de mezclar equipos.
10. Conseguir PDF del Pentacam de los centros de la región para validar con mapas que no salgan de Kaggle.
