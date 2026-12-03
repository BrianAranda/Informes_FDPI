"""Imágenes de pasos y de Grad-CAM para la presentación (estilo de las diapositivas 3.d de Lucas).

Correr desde cualquier carpeta:  python 02_presentacion/figuras_presentacion.py <carpeta con 2.webp, 3.png y 4.png>
Usa los datos y funciones de code/tf (mapeo.py y rotulos.py). Guarda PNG en 02_presentacion/img/.
"""
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "code" / "tf"))
import mapeo as mo      # noqa: E402
import rotulos as ro    # noqa: E402

IMG = RAIZ / "02_presentacion" / "img"
ORB = RAIZ / "code" / "tf" / "datos" / "zenodo" / "ORBSCAN_Dataset"
MAG = np.array([255, 0, 255], np.uint8)


def guardar(a, nombre, lado=None):
    im = Image.fromarray(a)
    if lado:
        im = im.resize((lado, lado), Image.NEAREST)
    im.save(IMG / f"{nombre}.png")
    print("guardada", nombre)


def leer_orb(k, m):
    pc, eye = k.rsplit("_", 1)
    return ro.leer(ORB / pc / eye / f"{pc}_{eye}_{m}.png")


def leer_kag(i, m):
    r = mo.kag.set_index("id").loc[i]
    return mo.leer(mo.ruta_kag(r, mo.EQUIV[m]))


# ----------------------------------------------------------------------------- rótulos
COL = {"grados y marcas": (204, 51, 17), "N/T": (0, 119, 187), "OD/OS": (238, 119, 51), "lupa 9 mm": (0, 153, 136)}


def pasos_rotulos(a, eq, pref, lado):
    g, masc, cajas = ro.detectar(a, eq)
    guardar(a, f"{pref}_1", lado)
    # 2) umbral en CIELab: oscuro y sin color, en todo el mapa
    txt = ro.pixeles_texto(a)
    m2 = np.full(a.shape, 255, np.uint8)
    m2[txt] = 0
    circ = ro.circulo(g)
    borde = circ ^ cv2.erode(circ.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    m2[borde] = (44, 106, 160)
    guardar(m2, f"{pref}_2", lado)
    # 3) componentes fuera del círculo, coloreadas por clase
    _, lab, _, _ = cv2.connectedComponentsWithStats((txt & ~circ).astype(np.uint8), connectivity=8)
    m3 = (a * 0.35 + 255 * 0.65).astype(np.uint8)
    for c in cajas:
        sub = lab[c["y"]:c["y"] + c["h"], c["x"]:c["x"] + c["w"]] > 0
        m3[c["y"]:c["y"] + c["h"], c["x"]:c["x"] + c["w"]][sub] = COL[c["clase"]]
    guardar(m3, f"{pref}_3", lado)
    # 4) blanco fuera del círculo de 9 mm
    guardar(ro.eliminar(a, g, 0 if eq == "orb" else 2), f"{pref}_4", lado)


# ----------------------------------------------------------------------------- mapeo
def pasos_mapeo(caso="Test/KCN_17", m="Pachymetry", lado=420):
    a = leer_kag(caso, m)
    g = mo.GEO[("kag", m)]
    esc = mo.escala_ct(a)
    pal = mo.PAL[(esc, m)]
    # recorte alrededor del centro, donde están la línea de progresión y el número impreso
    cx, cy, r = int(g["cx"]), int(g["cy"]), 40
    rec = lambda x: x[cy - r:cy + r, cx - r:cx + r]
    e = mo.etiquetar(a, pal, 10)

    def pintar(idx):
        out = np.empty(a.shape, np.uint8)
        out[idx >= 0] = pal[idx[idx >= 0]]
        out[idx < 0] = MAG
        return out

    guardar(rec(a), "map_1", lado)
    guardar(rec(pintar(e)), "map_2", lado)
    e3 = e.copy()
    e3[mo.no_plano(a, 5, 45)] = -1
    guardar(rec(pintar(e3)), "map_3", lado)
    _, (iy, ix) = ndimage.distance_transform_edt(e3 < 0, return_indices=True)
    e4 = e3[iy, ix]
    guardar(rec(pintar(e4)), "map_4", lado)
    mp = mo.MAP_FIS[esc]
    out = mo.PAL[("orb", m)][mp[e4]]
    guardar(rec(out), "map_5", lado)


if __name__ == "__main__":
    pasos_rotulos(leer_orb("9KKWQ_OS", "Pachymetry"), "orb", "rot_orb", 400)
    pasos_rotulos(leer_kag("Test/KCN_17", "Pachymetry"), "kag", "rot_kag", 400)
    pasos_mapeo()
    # Grad-CAM de la MobileNetV2 que pasó el grupo: última fila (CFNHV_OS, sano) y paquimetría con calor en el borde
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if src:
        g = Image.open(src / "2.webp").convert("RGB")
        g.crop((8, 1030, 306, 1328)).save(IMG / "gc_nt_original.png")
        g.crop((664, 1030, 962, 1328)).save(IMG / "gc_nt_ft.png")
        shutil.copy(src / "3.png", IMG / "gc_borde_original.png")
        shutil.copy(src / "4.png", IMG / "gc_borde_calor.png")
        print("copiadas las imágenes de Grad-CAM")
