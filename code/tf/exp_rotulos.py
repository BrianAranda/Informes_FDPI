"""Parte 2: control de la deteccion y eliminacion automatica de rotulos sobre una muestra de cada dataset.

Para cada imagen se cuenta que rotulos se detectaron fuera del circulo de 9 mm, si despues de
eliminar queda algun pixel de texto fuera del circulo, y que fraccion del dato (pixeles de color)
se pierde por recortar al circulo.
"""
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

import mapeo as mo
import rotulos as ro

AQUI = Path(__file__).resolve().parent
ORB = AQUI / "datos" / "zenodo" / "ORBSCAN_Dataset"
KAG = AQUI / "datos" / "kaggle"
SAL = AQUI / "resultados"
MAPAS_O = ["Pachymetry", "Axial", "Anterior", "Posterior"]
MAPAS_K = {"Pachymetry": "CT_A", "Axial": "Sag_A", "Anterior": "Elv_A", "Posterior": "Elv_P"}


def dato(a, equipo, mapa):
    """Pixeles con un color de la paleta del mapa (dato medido), sin grilla, anillos, texto ni fondo."""
    if equipo == "orb":
        return (mo.etiquetar(a, mo.PAL[("orb", mapa)], 4, palidos=True) >= 0) & ~mo.EST["PLANT"][mapa]
    esc = mo.escala_ct(a) if mapa == "Pachymetry" else "kag"
    return mo.etiquetar(a, mo.PAL[(esc, mapa)], 10) >= 0


def fila(a, equipo, mapa, ident):
    g, masc, cajas = ro.detectar(a, equipo)
    margen = 0 if equipo == "orb" else 2
    b = ro.eliminar(a, g, margen)
    _, resto, _ = ro.detectar(b, equipo, g=g, margen_px=margen)
    d = dato(a, equipo, mapa)
    dentro = ro.circulo(g, margen_px=margen)
    cuenta = {c: sum(1 for x in cajas if x["clase"] == c) for c in ro.CLASES}
    return dict(equipo=equipo, mapa=mapa, id=ident, pxmm=g["pxmm"], cx=g["cx"], cy=g["cy"],
                pix_rotulo=int(masc.sum()), pix_rotulo_despues=int(resto.sum()),
                dato_perdido=float((d & ~dentro).sum() / max(d.sum(), 1)), **{f"n_{c}": v for c, v in cuenta.items()})


def correr(n=100, seed=0):
    rng = np.random.default_rng(seed)
    filas = []
    ojos = sorted(p for p in ORB.glob("*/*") if p.is_dir())
    for p in rng.choice(ojos, n, replace=False):
        for m in MAPAS_O:
            filas.append(fila(ro.leer(p / f"{p.parent.name}_{p.name}_{m}.png"), "orb", m, f"{p.parent.name}_{p.name}"))
    casos = sorted(KAG.glob("*/*/case*"))
    for p in rng.choice(casos, n, replace=False):
        pref = next(p.glob("*_CT_A.jpg")).name.split("_CT_A")[0]
        for m, s in MAPAS_K.items():
            filas.append(fila(ro.leer(p / f"{pref}_{s}.jpg"), "kag", m, f"{p.parts[-3]}/{pref}"))
    df = pd.DataFrame(filas)
    df.to_csv(SAL / "rotulos_control.csv", index=False)
    return df


if __name__ == "__main__":
    df = correr()
    cols = [c for c in df.columns if c.startswith("n_")]
    print(df.groupby(["equipo", "mapa"])[cols + ["pix_rotulo_despues", "dato_perdido"]].mean().round(3))
    print(df.assign(**{f"ok_{c}": df[c] > 0 for c in cols}).groupby(["equipo", "mapa"])[[f"ok_{c}" for c in cols]].mean().round(3))
    print(df.groupby("equipo").pxmm.describe().round(2))
