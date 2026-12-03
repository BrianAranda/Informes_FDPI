"""Parte 2: evidencia de sesgo por rotulos con el modelo del PFI, en 20 ojos de test de CornOrb.

Para cada ojo y cada mapa se calcula la probabilidad de queratocono en tres versiones de la entrada:
  original    como se entreno (letras T/N tapadas, OS espejado);
  sin_marcas  ademas se pintan de blanco solo los pixeles de rotulo (grados y marcas del borde);
  propuesta   todo lo que esta fuera del circulo de 9 mm en blanco.
Sobre la original se calcula Grad-CAM de la clase predicha y la fraccion del calor que cae sobre
los rotulos y fuera del circulo de 9 mm.
"""
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

import modelo_pfi as mp
import rotulos as ro

AQUI = Path(__file__).resolve().parent
ORB = AQUI / "datos" / "zenodo" / "ORBSCAN_Dataset"
SAL = AQUI / "resultados"
SAL.mkdir(exist_ok=True)
SEED = 42
N_CLASE = 10


def elegir_ojos():
    man = pd.read_csv(mp.PESOS / "manifest_ojos_frac20.csv", dtype={"patient_code": str})
    lab = dict(zip(man.eye_key, man.label))
    test = mp.res("CAB_rn50_fusion")["claves_test"]          # 59 ojos de test del 20 % (nunca vistos)
    rng = np.random.default_rng(SEED)
    sel = []
    for y in (0, 1):
        ks = sorted(k for k in test if lab[k] == y)
        sel += [(k, y) for k in rng.choice(ks, N_CLASE, replace=False)]
    return sel


def caja_tn(shape):
    h, w = shape[:2]
    m = np.zeros((h, w), bool)
    bw, bh = int(np.ceil(mp.MARCA_X * w)), int(np.ceil(mp.MARCA_Y * h))
    m[h - bh:, :bw] = True
    m[h - bh:, w - bw:] = True
    return m


def correr():
    md = mp.modelos()
    filas, cams = [], {}
    for k, y in elegir_ojos():
        pc, eye = k.rsplit("_", 1)
        for m in mp.MAPAS:
            a = ro.leer(ORB / pc / eye / f"{pc}_{eye}_{m}.png")
            g, masc, cajas = ro.detectar(a, "orb")
            tn = caja_tn(a.shape)
            visibles = masc & ~tn                                  # rotulos que la red si ve
            x0 = mp.a_entrada(a, eye)
            x1 = mp.a_entrada(ro.sacar_solo_rotulos(a, visibles), eye)
            x2 = mp.a_entrada(ro.eliminar(a, g), eye)
            p0, p1, p2 = (md[m].prob(x) for x in (x0, x1, x2))
            pred = int(p0 >= mp.TAU[m])
            cam = md[m].gradcam(x0, pred)
            rot = mp.mascara_a_entrada(cv2.dilate(visibles.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0, eye)
            fuera = mp.mascara_a_entrada(~ro.circulo(g), eye)
            iy, ix = np.unravel_index(np.argmax(cam), cam.shape)
            filas.append(dict(ojo=k, real=y, mapa=m, p_original=p0, p_sin_marcas=p1, p_propuesta=p2, pred=pred,
                              tau=mp.TAU[m], calor_rotulos=float((cam * rot).sum() / cam.sum()),
                              area_rotulos=float(rot.mean()), calor_fuera=float((cam * fuera).sum() / cam.sum()),
                              area_fuera=float(fuera.mean()), pico_fuera=bool(fuera[iy, ix]),
                              n_rotulos=len(cajas)))
            cams[f"{k}|{m}"] = cam.astype(np.float16)
            cams[f"{k}|{m}|x0"] = x0
            cams[f"{k}|{m}|rot"] = rot
    df = pd.DataFrame(filas)
    df.to_csv(SAL / "orbscan_explicabilidad.csv", index=False)
    np.savez_compressed(AQUI / "datos" / "orbscan_cams.npz", **cams)
    return df


if __name__ == "__main__":
    df = correr()
    print(df.groupby("mapa")[["calor_rotulos", "area_rotulos", "calor_fuera", "area_fuera", "pico_fuera"]].mean().round(3))
