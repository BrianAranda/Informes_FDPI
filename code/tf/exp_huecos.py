"""Parte 3, diagnostico: que diferencia entre equipos hace que el modelo reentrenado vea normal al Pentacam.

Sobre los 59 ojos Orbscan de prueba en el formato comun limpio se prueban dos cambios:
  huecos rellenos  en CornOrb los queratoconos tienen mas area sin dato y el Pentacam completa todo el
                   circulo; los huecos toman el color vecino.
  degradado        el mapa pasa por el mismo camino que un Pentacam convertido: se reduce a 22,9 px/mm,
                   se guarda en JPEG de calidad 75 con color 4:2:0, se vuelve a etiquetar con la paleta,
                   se rellenan los pixeles sin paleta y se amplia de nuevo a 54 px/mm.
"""
from pathlib import Path

import cv2
import numpy as np
from scipy import ndimage
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import mapeo as mo
import modelo_pfi as mp
import rotulos as ro
from exp_formato_comun import elegir_tau, metricas

AQUI = Path(__file__).resolve().parent
ORB = AQUI / "datos" / "zenodo" / "ORBSCAN_Dataset"


PXMM_K = 22.9                         # px/mm medio del Pentacam en Kaggle


def degradar(c, m):
    """Orbscan limpio (540 px, 54 px/mm) -> mismo camino que un Pentacam convertido."""
    lado = int(round(mo.LADO * PXMM_K / mo.PXMM_C))
    chico = cv2.resize(c, (lado, lado), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", chico[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 75])
    chico = cv2.imdecode(buf, cv2.IMREAD_COLOR)[..., ::-1]
    e = mo.etiquetar(chico, mo.PAL[("orb", m)], 10)
    e[mo.no_plano(chico, 5, 45)] = -1
    blanco = chico.min(2) > 235
    _, (iy, ix) = ndimage.distance_transform_edt((e < 0) & ~blanco, return_indices=True)
    e = e[iy, ix]
    out = np.full(chico.shape, 255, np.uint8)
    out[e >= 0] = mo.PAL[("orb", m)][e[e >= 0]]
    out = cv2.resize(out, (mo.LADO, mo.LADO), interpolation=cv2.INTER_NEAREST)
    out[~mo.mascara_circulo(mo.CENTRO)] = 255
    return out


def correr():
    z = np.load(AQUI / "datos" / "vectores_orbscan_limpio.npz", allow_pickle=True)
    r = mp.res("CAB_rn50_fusion")
    n = len(r["claves_pool"])
    man = pd.read_csv(mp.PESOS / "manifest_ojos_frac20.csv").set_index("eye_key")
    cl = list(z["claves"])
    y = man.loc[cl, "label"].to_numpy(int)
    f = man.loc[cl, "fold"].to_numpy(int)[:n]
    md = mp.modelos()
    oof, P0, P1, P2 = {}, {}, {}, {}
    for m in mp.MAPAS:
        X = z[m]
        oof[m] = np.zeros(n)
        cs = []
        for k in mp.FOLDS:
            c = make_pipeline(StandardScaler(), LogisticRegression(C=0.1, class_weight="balanced", max_iter=5000))
            c.fit(X[:n][f != k], y[:n][f != k])
            oof[m][f == k] = c.predict_proba(X[:n][f == k])[:, 1]
            cs.append(c)
        V1, V2 = [], []
        for kk in cl[n:]:
            pc, eye = kk.rsplit("_", 1)
            a = ro.leer(ORB / pc / eye / f"{pc}_{eye}_{m}.png")
            V1.append(md[m].vector(mp.a_entrada(mo.orbscan_limpio(a, m, eye, rellenar=True), "OD")))
            V2.append(md[m].vector(mp.a_entrada(degradar(mo.orbscan_limpio(a, m, eye), m), "OD")))
        P0[m] = np.mean([c.predict_proba(X[n:])[:, 1] for c in cs], 0)
        P1[m] = np.mean([c.predict_proba(np.array(V1))[:, 1] for c in cs], 0)
        P2[m] = np.mean([c.predict_proba(np.array(V2))[:, 1] for c in cs], 0)
    tau = elegir_tau(y[:n], np.mean([oof[m] for m in mp.MAPAS], 0))
    yt = y[n:]
    filas = []
    for nombre, P in (("con huecos", P0), ("huecos rellenos", P1), ("degradado", P2)):
        pf = np.mean([P[m] for m in mp.MAPAS], 0)
        filas.append(dict(version=nombre, **metricas(yt, pf, tau), p_media_N=pf[yt == 0].mean(), p_media_QC=pf[yt == 1].mean(),
                          **{f"auc_{m}": roc_auc_score(yt, P[m]) for m in mp.MAPAS}))
    df = pd.DataFrame(filas)
    df.to_csv(AQUI / "resultados" / "huecos.csv", index=False)
    return df


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    print(correr().round(3).to_string())
