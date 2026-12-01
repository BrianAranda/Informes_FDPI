"""¿La escala de color de la paquimetría de CornOrb es absoluta?

Toma el color modal en un anillo de 9 a 13 px alrededor del punto más delgado (coordenadas del CSV)
y lo compara con pachy_thinnest_um. Si la escala es absoluta, cada color cae en un rango estrecho de espesor.
Uso: python escala_paquimetria.py [carpeta Investigaciones del PFI]
"""
import sys
import pathlib
from collections import Counter

import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

BASE = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else
                    r"C:\Users\Usuario\Documents\5to año\IC522 - Proyecto final integrador\Investigaciones")
SALIDA = pathlib.Path(__file__).resolve().parents[1] / "evidencias"
CENTRO, PX_MM = 269.0, 54.0  # mapas de paquimetría de 540 px, grilla de 1 mm

df = pd.read_csv(BASE / "clinical_data_and_labels.csv", dtype={"patient_code": str})
df = df.drop_duplicates(["patient_code", "eye"]).reset_index(drop=True)
df["patient_code"] = df.patient_code.str.replace("3E+132", "3E132", regex=False)

yy, xx = np.mgrid[:540, :540]
filas = []
for _, r in df.iterrows():
    p = BASE / "ORBSCAN_Dataset" / r.patient_code / r.eye / f"{r.patient_code}_{r.eye}_Pachymetry.png"
    im = cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_COLOR)[..., ::-1]
    cx = CENTRO + r.pachy_thinnest_x * PX_MM
    cy = CENTRO - r.pachy_thinnest_y * PX_MM  # y del CSV hacia arriba
    d2 = (xx - cx) ** 2 + (yy - cy) ** 2
    px = im[(d2 >= 9 ** 2) & (d2 <= 13 ** 2)].reshape(-1, 3)
    px = px[(px.max(1).astype(int) - px.min(1)) > 60]  # descarta grises, blancos y negros
    if len(px) >= 20:
        modal = Counter(map(tuple, px)).most_common(1)[0][0]
        filas.append((r.pachy_thinnest_um, tuple(int(v) for v in modal)))

t = pd.DataFrame(filas, columns=["espesor", "color"])
t = t[t.espesor.between(300, 700)]
g = t.groupby("color").espesor.agg(n="count", mediana="median",
                                   p10=lambda s: s.quantile(0.1), p90=lambda s: s.quantile(0.9))
g = g[g.n >= 8].sort_values("mediana")
print(f"Ojos con color válido: {len(t)}. Colores con al menos 8 ojos: {len(g)}")
print(g.round(1).to_string())
orden = t[t.color.isin(g.index)].color.map({c: i for i, c in enumerate(g.index)})
rho, _ = spearmanr(orden, t.loc[orden.index, "espesor"])
print(f"Spearman entre el orden de la banda y el espesor del CSV: {rho:.3f}")

# colores pálidos: mezcla al 50 % con blanco de un color puro, (c + 255) / 2
puros = [c for c in g.index if min(c) < 120]
for c in g.index:
    if min(c) >= 120:
        base = min(puros, key=lambda q: np.abs((np.array(q) + 255) / 2 - np.array(c)).sum())
        mezcla = tuple(int(v) for v in (np.array(base) + 255) // 2)
        print(f"pálido {c}: ({base} + 255) / 2 = {mezcla}")

fig, ax = plt.subplots(figsize=(6.5, 4))
for i, (c, r) in enumerate(g.iterrows()):
    col = np.array(c) / 255
    ax.plot([r.p10, r.p90], [i, i], color=col, lw=3)
    ax.plot(r.mediana, i, "s", color=col, mec="k", ms=7)
ax.set_xlabel("Espesor en el punto más delgado según el CSV (µm)")
ax.set_ylabel("Color de banda (ordenado)")
ax.set_yticks([])
ax.grid(alpha=0.4)
SALIDA.mkdir(exist_ok=True)
fig.savefig(SALIDA / "escala_paquimetria.png", dpi=120, bbox_inches="tight")
