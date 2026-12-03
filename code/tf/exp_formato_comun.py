"""Parte 3, experimento complementario: ultima capa reentrenada sobre el formato comun.

El modelo del PFI depende de las marcas del Orbscan (grilla, anillos, numeros), asi que no sirve
para juzgar un mapa convertido, que no las tiene. Para validar el mapeo se reentrena SOLO la ultima
capa, con la receta del PFI (ResNet50 de ImageNet congelada, regresion logistica con C = 0,1 y
clases balanceadas, los mismos 225 ojos de entrenamiento, los mismos 5 folds y el umbral tau que
asegura sensibilidad >= 0,95 en validacion), pero con los mapas Orbscan en el formato comun limpio.
Despues se comparan los 20 casos Pentacam con su paleta original y con la paleta Orbscan.
"""
from pathlib import Path

import math
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import mapeo as mo
import modelo_pfi as mp
import rotulos as ro

AQUI = Path(__file__).resolve().parent
ORB = AQUI / "datos" / "zenodo" / "ORBSCAN_Dataset"
SAL = AQUI / "resultados"
OBJ_SENS = 0.95


def elegir_tau(y, p, objetivo=OBJ_SENS):
    """Mayor tau con sensibilidad >= objetivo (misma regla del PFI)."""
    pos = np.sort(np.asarray(p, float)[np.asarray(y) == 1])[::-1]
    return float(pos[int(math.ceil(objetivo * len(pos))) - 1])


def vectores_orbscan():
    f = AQUI / "datos" / "vectores_orbscan_limpio.npz"
    r = mp.res("CAB_rn50_fusion")
    claves = r["claves_pool"] + r["claves_test"]
    if f.exists():
        z = np.load(f, allow_pickle=True)
        if list(z["claves"]) == claves:
            return claves, {m: z[m] for m in mp.MAPAS}
    md = mp.modelos()
    V = {m: [] for m in mp.MAPAS}
    for i, k in enumerate(claves):
        pc, eye = k.rsplit("_", 1)
        for m in mp.MAPAS:
            a = ro.leer(ORB / pc / eye / f"{pc}_{eye}_{m}.png")
            V[m].append(md[m].vector(mp.a_entrada(mo.orbscan_limpio(a, m, eye), "OD")))
        if (i + 1) % 50 == 0:
            print(f"  {i + 1}/{len(claves)} ojos", flush=True)
    V = {m: np.array(v) for m, v in V.items()}
    np.savez_compressed(f, claves=np.array(claves), **V)
    return claves, V


def cabeza_torch(clf):
    """Regresion logistica (con su estandarizacion) -> capa lineal equivalente sobre el vector crudo."""
    sc, lr = clf[0], clf[-1]
    w = lr.coef_[0] / sc.scale_
    b = lr.intercept_[0] - float((lr.coef_[0] * sc.mean_ / sc.scale_).sum())
    lin = nn.Linear(len(w), 1)
    lin.weight.data = torch.tensor(w[None], dtype=torch.float32)
    lin.bias.data = torch.tensor([b], dtype=torch.float32)
    return nn.Sequential(nn.Dropout(0.3), lin).to(mp.DEVICE).eval()


def metricas(y, p, tau):
    y, p = np.asarray(y), np.asarray(p)
    pred = (p >= tau).astype(int)
    tp = int(((y == 1) & (pred == 1)).sum()); fn = int(((y == 1) & (pred == 0)).sum())
    tn = int(((y == 0) & (pred == 0)).sum()); fp = int(((y == 0) & (pred == 1)).sum())
    return dict(VP=tp, FN=fn, VN=tn, FP=fp, sens=tp / max(tp + fn, 1), esp=tn / max(tn + fp, 1),
                auc=float(roc_auc_score(y, p)) if len(set(y)) == 2 else float("nan"))


def correr():
    man = pd.read_csv(mp.PESOS / "manifest_ojos_frac20.csv", dtype={"patient_code": str}).set_index("eye_key")
    r = mp.res("CAB_rn50_fusion")
    claves, V = vectores_orbscan()
    n_pool = len(r["claves_pool"])
    y = man.loc[claves, "label"].to_numpy(int)
    folds = man.loc[claves, "fold"].to_numpy(int)
    y_pool, y_test, f_pool = y[:n_pool], y[n_pool:], folds[:n_pool]

    modelos, oof, p_test = {}, {}, {}
    for m in mp.MAPAS:
        X = V[m]
        oof[m], modelos[m] = np.zeros(n_pool), []
        for k in mp.FOLDS:
            tr, va = f_pool != k, f_pool == k
            clf = make_pipeline(StandardScaler(), LogisticRegression(C=0.1, class_weight="balanced", max_iter=5000))
            clf.fit(X[:n_pool][tr], y_pool[tr])
            oof[m][va] = clf.predict_proba(X[:n_pool][va])[:, 1]
            modelos[m].append(clf)
        p_test[m] = np.mean([c.predict_proba(X[n_pool:])[:, 1] for c in modelos[m]], 0)
    oof_f = np.mean([oof[m] for m in mp.MAPAS], 0)
    tau = elegir_tau(y_pool, oof_f)
    filas = [dict(conjunto="Orbscan validación (OOF)", n=n_pool, **metricas(y_pool, oof_f, tau)),
             dict(conjunto="Orbscan prueba", n=len(y_test), **metricas(y_test, np.mean([p_test[m] for m in mp.MAPAS], 0), tau))]
    taus = {m: elegir_tau(y_pool, oof[m]) for m in mp.MAPAS}

    # Pentacam: mismas imagenes que exp_pentacam (crudo, sin rotulos y convertido)
    bb = mp.modelos()[mp.MAPAS[0]].backbone
    nuevos = {m: mp.ModeloMapa(bb, m, [cabeza_torch(c) for c in modelos[m]]) for m in mp.MAPAS}
    z = np.load(AQUI / "datos" / "pentacam_cams.npz")
    casos = mo.kag.set_index("id")
    dfp = pd.read_csv(SAL / "pentacam_validacion.csv")
    ids = list(dict.fromkeys(dfp.caso))
    yk = np.array([int(casos.loc[i, "clase"] == "Keratoconus") for i in ids])
    filas_p, cams = [], {}
    for v in ("crudo", "sin_rotulos", "convertido"):
        P = {m: np.array([nuevos[m].prob(z[f"{i.replace('/', '~')}|{m}|{v}|x"]) for i in ids]) for m in mp.MAPAS}
        pf = np.mean([P[m] for m in mp.MAPAS], 0)
        filas.append(dict(conjunto=f"Pentacam {v}", n=len(ids), **metricas(yk, pf, tau)))
        for j, i in enumerate(ids):
            filas_p.append(dict(caso=i, real=yk[j], version=v, p_fusion=pf[j], pred=int(pf[j] >= tau),
                                **{f"p_{m}": P[m][j] for m in mp.MAPAS}))
        if v == "convertido":
            for i, yy in zip(ids, yk):
                for m in mp.MAPAS:
                    x = z[f"{i.replace('/', '~')}|{m}|{v}|x"]
                    cams[f"{i.replace('/', '~')}|{m}"] = nuevos[m].gradcam(x, int(nuevos[m].prob(x) >= taus[m]))
    res = pd.DataFrame(filas)
    res.to_csv(SAL / "formato_comun_resumen.csv", index=False)
    pd.DataFrame(filas_p).to_csv(SAL / "formato_comun_pentacam.csv", index=False)
    np.savez_compressed(AQUI / "datos" / "formato_comun_cams.npz", **{k: v.astype(np.float16) for k, v in cams.items()})
    pd.Series(dict(tau=tau, **{f"tau_{m}": t for m, t in taus.items()})).to_csv(SAL / "formato_comun_tau.csv")
    return res, tau


if __name__ == "__main__":
    res, tau = correr()
    print("tau =", round(tau, 3))
    print(res.round(3).to_string())
