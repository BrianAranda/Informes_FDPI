"""Parte 3, control: el modelo del PFI sobre los mismos 20 ojos Orbscan llevados al formato comun limpio.

Si el modelo acierta igual con el Orbscan limpio, una falla con el Pentacam convertido se le puede
atribuir al mapeo. Si tambien falla con el Orbscan limpio, el modelo depende de las marcas del
Orbscan (grilla, anillos y numeros) y no sirve para juzgar el mapeo.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

import mapeo as mo
import modelo_pfi as mp
import rotulos as ro
from exp_orbscan import elegir_ojos

AQUI = Path(__file__).resolve().parent
ORB = AQUI / "datos" / "zenodo" / "ORBSCAN_Dataset"
SAL = AQUI / "resultados"


def correr():
    md = mp.modelos()
    filas = []
    for k, y in elegir_ojos():
        pc, eye = k.rsplit("_", 1)
        for m in mp.MAPAS:
            a = ro.leer(ORB / pc / eye / f"{pc}_{eye}_{m}.png")
            p = md[m].prob(mp.a_entrada(mo.orbscan_limpio(a, m, eye), "OD"))
            filas.append(dict(ojo=k, real=y, mapa=m, p=p, pred=int(p >= mp.TAU[m])))
    df = pd.DataFrame(filas)
    df.to_csv(SAL / "orbscan_limpio.csv", index=False)
    return df


if __name__ == "__main__":
    df = correr()
    for m, g in df.groupby("mapa"):
        print(m, "AUC", round(roc_auc_score(g.real, g.p), 3), "aciertos", int((g.pred == g.real).sum()))
    f = df.groupby(["ojo", "real"]).p.mean().reset_index()
    pred = (f.p >= mp.TAU["fusion"]).astype(int)
    print("fusion AUC", round(roc_auc_score(f.real, f.p), 3), "aciertos", int((pred == f.real).sum()), "de", len(f),
          "VP", int(((pred == 1) & (f.real == 1)).sum()), "FN", int(((pred == 0) & (f.real == 1)).sum()),
          "VN", int(((pred == 0) & (f.real == 0)).sum()), "FP", int(((pred == 1) & (f.real == 0)).sum()))
