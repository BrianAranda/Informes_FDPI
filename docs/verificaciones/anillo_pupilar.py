"""Radio del anillo blanco central (contorno pupilar) en los mapas de elevación anterior de CornOrb.

Mide el radio con la transformada de Hough sobre los píxeles blancos y compara normales con queratoconos.
Uso: python anillo_pupilar.py [carpeta Investigaciones del PFI]
"""
import sys
import pathlib

import cv2
import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu, spearmanr
from sklearn.metrics import roc_auc_score

BASE = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else
                    r"C:\Users\Usuario\Documents\5to año\IC522 - Proyecto final integrador\Investigaciones")
SALIDA = pathlib.Path(__file__).resolve().parents[1] / "evidencias"
PX_MM = 56  # grilla de 1 mm en los mapas de elevación (560 px)
ANG = np.linspace(0, 2 * np.pi, 180, endpoint=False)


def leer(p):
    return cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_COLOR)


def mascara_blanca(im):
    h, w = im.shape[:2]
    m = (im.min(2) > 235).astype(np.uint8) * 255
    yy, xx = np.mgrid[:h, :w]
    m[(xx - w / 2) ** 2 + (yy - h / 2) ** 2 > 230 ** 2] = 0  # fuera queda el fondo blanco sin datos
    return m


def fraccion_blanca(m, x, y, r):
    """Parte del perímetro del círculo que cae sobre píxeles blancos (con 2 px de tolerancia)."""
    v = np.zeros(len(ANG), bool)
    for dr in (-2, -1, 0, 1, 2):
        qx = np.clip((x + (r + dr) * np.cos(ANG)).round().astype(int), 0, m.shape[1] - 1)
        qy = np.clip((y + (r + dr) * np.sin(ANG)).round().astype(int), 0, m.shape[0] - 1)
        v |= m[qy, qx] > 0
    return v.mean()


def anillo(im):
    m = mascara_blanca(im)
    cs = cv2.HoughCircles(cv2.GaussianBlur(m, (5, 5), 1.5), cv2.HOUGH_GRADIENT, dp=1, minDist=5,
                          param1=100, param2=15, minRadius=25, maxRadius=200)
    mejor = (np.nan, np.nan, np.nan, 0.0)
    if cs is not None:
        for x, y, r in cs[0][:30]:
            f = fraccion_blanca(m, x, y, r)
            if f > mejor[3]:
                mejor = (x, y, r, f)
    return mejor


df = pd.read_csv(BASE / "clinical_data_and_labels.csv", dtype={"patient_code": str})
df = df.drop_duplicates(["patient_code", "eye"]).reset_index(drop=True)
df["patient_code"] = df.patient_code.str.replace("3E+132", "3E132", regex=False)
df["ruta"] = [BASE / "ORBSCAN_Dataset" / p / e / f"{p}_{e}_Anterior.png" for p, e in zip(df.patient_code, df.eye)]
df[["x", "y", "r_px", "frac"]] = [anillo(leer(p)) for p in df.ruta]

d = df[df.frac >= 0.8].copy()
d["diam_mm"] = 2 * d.r_px / PX_MM
print(f"Anillo válido (>= 80 % del perímetro blanco): {len(d)} de {len(df)} ojos")
print(d.groupby("label").diam_mm.describe().round(2))
p = mannwhitneyu(d.diam_mm[d.label == 1], d.diam_mm[d.label == 0]).pvalue
print(f"AUC del diámetro para queratocono: {roc_auc_score(d.label, d.diam_mm):.3f} (Mann-Whitney p = {p:.1e})")
rho, pv = spearmanr(d.age_years, d.diam_mm)
print(f"Spearman edad-diámetro: {rho:.3f} (p = {pv:.1e})")
print(f"AUC de la edad (menor edad) para queratocono: {roc_auc_score(d.label, -d.age_years):.3f}")

# panel de verificación visual: ojos en distintos cuantiles del radio
sel = d.sort_values("r_px").iloc[[int(q * (len(d) - 1)) for q in (0.0, 0.05, 0.25, 0.5, 0.75, 0.95, 1.0)]]
T = 300
panel = np.full((T, T * len(sel), 3), 255, np.uint8)
for k, (_, r) in enumerate(sel.iterrows()):
    im = leer(r.ruta)
    cv2.circle(im, (int(r.x), int(r.y)), int(r.r_px), (255, 0, 255), 3)
    cv2.putText(im, f"d={r.diam_mm:.1f} mm  edad {r.age_years}  y={r.label}", (8, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    panel[:, k * T:(k + 1) * T] = cv2.resize(im, (T, T), interpolation=cv2.INTER_AREA)
SALIDA.mkdir(exist_ok=True)
cv2.imencode(".png", panel)[1].tofile(str(SALIDA / "anillo_pupilar.png"))
