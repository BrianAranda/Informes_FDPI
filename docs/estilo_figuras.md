# Estilo de las figuras para el informe

Regla del grupo para que las figuras de Matplotlib tengan la misma tipografía y el mismo tamaño de letra que el informe en LaTeX.

## Configuración

Va al principio de cada notebook, antes de la primera figura.

```python
import matplotlib.pyplot as plt

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
    "mathtext.fontset": "stix", "grid.alpha": 0.4,
    "font.size": 11, "axes.labelsize": 11, "axes.titlesize": 11,
    "xtick.labelsize": 11, "ytick.labelsize": 11, "legend.fontsize": 11,
    "figure.figsize": (6.5, 4), "figure.dpi": 120,
    "savefig.dpi": 300, "savefig.format": "pdf", "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
})
```

## Tamaño

La letra es de 11 pt y cada figura se exporta al tamaño real que va a tener en el informe. Así se ve en 11 pt en todas.

```python
ANCHO = 469.47049 / 72.27  # \linewidth de la plantilla, en pulgadas

def ancho(f):
    return f * ANCHO  # f = fraccion del \linewidth que ocupa la figura

fig, ax = plt.subplots(figsize=(ancho(0.6), 3))
```

- `f` es 1,0 para las grillas de imágenes y alrededor de 0,6 para un gráfico simple.
- En LaTeX se inserta sin escalar, con `\includegraphics{...}` o con `width=<f>\linewidth` usando la misma `f`.
- El `\linewidth` de 469.47049 pt es el de la plantilla de `main`. Dentro de un `itemize` es menor. Si cambia la plantilla, se mide así (en una carpeta temporal, para no tocar `build/`):

```bash
pdflatex -output-directory=<carpeta temporal> "\AtBeginDocument{\typeout{LW=\the\linewidth}}\input{main.tex}"
```

## Al exportar

- Las figuras del informe van en **PDF y sin título**. El título va en el `\caption` de LaTeX.
- **No usar `bbox_inches="tight"` en las figuras del informe**, porque recorta los costados y cambia el ancho. Conviene recortar solo arriba y abajo.
- En las grillas de imágenes, el alto se elige para que las imágenes llenen el ancho de su columna. Los paneles se identifican con (a), (b)... como `xlabel`.
- Los captions son de un solo renglón. Lo que sobre va en el texto, en la primera referencia.
- En el notebook las figuras se muestran en JPEG, para que pese menos: `%config InlineBackend.figure_formats = ["jpeg"]`.

Las figuras de `docs/figuras/` del prototipo son PNG para la presentación y no siguen todavía la regla del tamaño. Hay que volver a exportarlas así cuando pasen al informe.
