"""Parte 3: validacion del mapeo Pentacam -> Orbscan con el modelo del PFI, sin reentrenar.

20 casos del Independent Test Set de Kaggle (10 normales y 10 queratoconos, semilla 42). Cada caso
se evalua en tres versiones de sus 4 mapas equivalentes:
  crudo         la imagen de Kaggle tal cual, con el preprocesamiento del PFI (esquinas tapadas, OS espejado);
  sin_rotulos   circulo de 9 mm a 54 px/mm, fondo blanco y OS espejado, con la paleta del Pentacam;
  convertido    lo mismo, con la paleta Orbscan (mapeo fisico en paquimetria y por pool en el resto).
"""
from pathlib import Path

import numpy as np
import pandas as pd

import mapeo as mo
import modelo_pfi as mp

AQUI = Path(__file__).resolve().parent
SAL = AQUI / "resultados"
SAL.mkdir(exist_ok=True)
SEED = 42
N_CLASE = 10


def elegir_casos():
    k = mo.kag
    rng = np.random.default_rng(SEED)
    sel = []
    for clase in ("Normal", "Keratoconus"):
        ids = sorted(k[(k.split == "Test") & (k.clase == clase)].id)
        sel += list(rng.choice(ids, N_CLASE, replace=False))
    return k.set_index("id").loc[sel].reset_index()


def versiones(r, m):
    a = mo.leer(mo.ruta_kag(r, mo.EQUIV[m]))
    return {"crudo": mp.a_entrada(a, r.eye),
            "sin_rotulos": mp.a_entrada(mo.pentacam_sin_rotulos(a, m, r.eye), "OD"),
            "convertido": mp.a_entrada(mo.pentacam_a_orbscan(a, m, r.eye), "OD")}


def correr():
    md = mp.modelos()
    filas, cams = [], {}
    for _, r in elegir_casos().iterrows():
        y = int(r.clase == "Keratoconus")
        esc = mo.escala_ct(mo.leer(mo.ruta_kag(r, "CT_A")))
        for m in mp.MAPAS:
            for v, x in versiones(r, m).items():
                p = md[m].prob(x)
                filas.append(dict(caso=r.id, ojo=r.eye, real=y, escala_ct=esc, mapa=m, version=v, p=p,
                                  pred=int(p >= mp.TAU[m])))
                if v == "convertido":
                    cams[f"{r.id}|{m}"] = md[m].gradcam(x, int(p >= mp.TAU[m])).astype(np.float16)
                cams[f"{r.id}|{m}|{v}|x"] = x
    df = pd.DataFrame(filas)
    df.to_csv(SAL / "pentacam_validacion.csv", index=False)
    np.savez_compressed(AQUI / "datos" / "pentacam_cams.npz", **{k.replace("/", "~"): v for k, v in cams.items()})
    return df


def fusion(df):
    f = df.groupby(["caso", "version"]).agg(real=("real", "first"), p=("p", "mean")).reset_index()
    f["pred"] = (f.p >= mp.TAU["fusion"]).astype(int)
    return f


if __name__ == "__main__":
    from sklearn.metrics import roc_auc_score
    df = correr()
    f = fusion(df)
    for v, d in f.groupby("version"):
        tp = int(((d.real == 1) & (d.pred == 1)).sum()); fn = int(((d.real == 1) & (d.pred == 0)).sum())
        tn = int(((d.real == 0) & (d.pred == 0)).sum()); fp = int(((d.real == 0) & (d.pred == 1)).sum())
        print(f"{v:12s} TP={tp} FN={fn} TN={tn} FP={fp} AUC={roc_auc_score(d.real, d.p):.3f}")
    for (v, m), d in df.groupby(["version", "mapa"]):
        print(f"{v:12s} {m:11s} AUC={roc_auc_score(d.real, d.p):.3f} aciertos={(d.pred == d.real).sum()}/20")
