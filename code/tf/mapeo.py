"""Conversion Pentacam -> Orbscan (formato comun), con el estado que calcula prototipo_tf.ipynb.

El prototipo extrae las paletas, calibra la paquimetria, arma los vinculos entre colores y guarda
todo en datos/estado_mapeo.pkl. Las funciones de este modulo son las mismas del prototipo.
"""
import pickle
from pathlib import Path

import cv2
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage import color

AQUI = Path(__file__).resolve().parent
EST = pickle.load(open(AQUI / "datos" / "estado_mapeo.pkl", "rb"))
PAL, GEO, MAP_FIS, MAPEO = EST["PAL"], EST["GEO"], EST["MAP_FIS"], EST["MAPEO"]
kag = EST["kag"]
EQUIV = {"Pachymetry": "CT_A", "Axial": "Sag_A", "Anterior": "Elv_A", "Posterior": "Elv_P"}
LADO, PXMM_C = 540, 54.0


def leer(p):
    return cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_COLOR)[..., ::-1].copy()


def ruta_kag(r, m):
    d = AQUI / "datos" / "kaggle" / Path(r.dir).parts[-3] / Path(r.dir).parts[-2] / Path(r.dir).parts[-1]
    return d / f"{r.pref}_{m}.jpg"


def codigo(px):
    return (px[..., 0].astype(np.int64) << 16) | (px[..., 1].astype(np.int64) << 8) | px[..., 2]


def decodigo(c):
    return np.stack([(c >> 16) & 255, (c >> 8) & 255, c & 255], -1).astype(np.uint8)


def no_plano(a, k=5, tol=3):
    med = np.dstack([cv2.medianBlur(np.ascontiguousarray(a[..., c]), k) for c in range(3)])
    return np.abs(a.astype(int) - med).max(-1) > tol


def etiquetar(a, pal, umbral, palidos=False):
    ref = np.vstack([pal, (pal.astype(int) + 255) // 2]).astype(np.uint8) if palidos else pal
    u, inv = np.unique(codigo(a.reshape(-1, 3)), return_inverse=True)
    d, i = cKDTree(color.rgb2lab(ref[None])[0]).query(color.rgb2lab(decodigo(u)[None])[0])
    i = i % len(pal)
    i[d > umbral] = -1
    return i[inv.ravel()].reshape(a.shape[:2])


def mascara_circulo(g, radio_mm=4.5, margen_px=0):
    Y, X = np.mgrid[:int(g["lado"]), :int(g["lado"])]
    return (X - g["cx"]) ** 2 + (Y - g["cy"]) ** 2 <= (radio_mm * g["pxmm"] - margen_px) ** 2


CENTRO = dict(cx=(LADO - 1) / 2, cy=(LADO - 1) / 2, pxmm=PXMM_C, lado=LADO)


def _afin(g):
    s = PXMM_C / g["pxmm"]
    return np.float32([[s, 0, (LADO - 1) / 2 - s * g["cx"]], [0, s, (LADO - 1) / 2 - s * g["cy"]]])


def a_comun_idx(idx, g, eye):
    out = cv2.warpAffine(idx.astype(np.float32), _afin(g), (LADO, LADO), flags=cv2.INTER_NEAREST,
                         borderValue=-2).astype(int)
    out[~mascara_circulo(CENTRO)] = -2
    return out[:, ::-1] if eye == "OS" else out


def escala_ct(a):
    """La escala de la paquimetria (A o B) que explica mas pixeles del circulo."""
    dentro = mascara_circulo(GEO[("kag", "Pachymetry")], margen_px=3)
    f = {esc: (etiquetar(a, PAL[(esc, "Pachymetry")], 8)[dentro] >= 0).mean() for esc in ("kag", "kagB")}
    return max(f, key=f.get)


def pentacam_a_orbscan(a, m, eye, mapeo=None):
    """Mapa Pentacam -> paleta Orbscan, ojo derecho, circulo de 9 mm a 54 px/mm y fondo blanco."""
    g = GEO[("kag", m)]
    esc = escala_ct(a) if m == "Pachymetry" else "kag"
    if m == "Pachymetry" and mapeo is None:
        mapeo = MAP_FIS[esc]
    e = etiquetar(a, PAL[(esc, m)], 10)
    e[no_plano(a, 5, 45)] = -1                       # lineas finas de color: sin dato
    dentro = mascara_circulo(g, margen_px=2)
    falta = (e < 0) & dentro
    _, (iy, ix) = ndimage.distance_transform_edt(e < 0, return_indices=True)
    e[falta] = e[iy[falta], ix[falta]]               # relleno con el color etiquetado mas cercano
    e[~dentro] = -2
    idx = a_comun_idx(e, g, eye)
    mapeo = MAPEO[m] if mapeo is None else mapeo
    out = np.full((LADO, LADO, 3), 255, np.uint8)
    out[idx >= 0] = PAL[("orb", m)][mapeo[idx[idx >= 0]]]
    return out


def orbscan_limpio(a, m, eye, rellenar=False):
    """Control: un mapa Orbscan llevado al mismo formato comun que el Pentacam convertido.

    Cada pixel se asigna a su color de paleta (los recuadros semitransparentes cuentan como el color
    de abajo). La grilla, los anillos, los numeros y las lineas se rellenan con el color de paleta
    mas cercano, y los huecos sin dato (blancos) quedan blancos, salvo con rellenar=True."""
    g = GEO[("orb", m)]
    pal = PAL[("orb", m)]
    BL = len(pal)                                     # clase extra para el blanco sin dato
    e = etiquetar(a, pal, 4, palidos=True)
    fija = EST["PLANT"][m]                            # grilla, anillos, cruz y marcas: igual en todas
    blanco = (a.min(2) > 235) & ~fija
    # 1) huecos sin dato: zonas blancas de mas de 17 px (0,3 mm); las chicas son anillos y marcas blancas
    hueco = cv2.morphologyEx(blanco.astype(np.uint8), cv2.MORPH_OPEN, np.ones((17, 17), np.uint8)).astype(bool)
    e[hueco] = BL
    # 2) la grilla, el texto y las marcas blancas chicas toman la clase vecina mas cercana (color o hueco)
    _, (iy, ix) = ndimage.distance_transform_edt((e < 0) | fija | (blanco & ~hueco), return_indices=True)
    e = e[iy, ix]
    if rellenar:                                      # prueba: los huecos toman el color vecino, como en el Pentacam
        _, (iy, ix) = ndimage.distance_transform_edt(e == BL, return_indices=True)
        e = e[iy, ix]
    e[e == BL] = -1                                   # los huecos sin dato quedan blancos
    out = np.full(a.shape, 255, np.uint8)
    out[e >= 0] = PAL[("orb", m)][e[e >= 0]]
    out = cv2.warpAffine(out, _afin(g), (LADO, LADO), flags=cv2.INTER_NEAREST, borderValue=(255, 255, 255))
    out[~mascara_circulo(CENTRO)] = 255
    return out[:, ::-1].copy() if eye == "OS" else out


def pentacam_sin_rotulos(a, m, eye):
    """Misma geometria del formato comun, pero con la paleta original del Pentacam."""
    g = GEO[("kag", m)]
    out = cv2.warpAffine(a, _afin(g), (LADO, LADO), flags=cv2.INTER_NEAREST, borderValue=(255, 255, 255))
    out[~mascara_circulo(CENTRO, margen_px=2 * PXMM_C / g["pxmm"])] = 255
    return out[:, ::-1].copy() if eye == "OS" else out
