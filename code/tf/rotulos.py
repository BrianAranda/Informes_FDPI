"""Deteccion y eliminacion automatica de rotulos en mapas Orbscan y Pentacam.

1. Geometria de cada imagen. En el Orbscan el centro del mapa es el centro de la imagen y los
   px/mm salen de la separacion de la grilla azul de 1 mm. En el Pentacam el disco con dato se
   segmenta por saturacion y se le ajusta un circulo de 9 mm por minimos cuadrados.
2. Rotulos. Se marcan los pixeles oscuros y casi sin color (texto y marcas) que estan fuera del
   circulo de 9 mm y se agrupan en componentes conexas. Cada componente se clasifica por su
   posicion, porque cada software dibuja sus rotulos siempre en el mismo lugar.
3. Eliminacion. Todo lo que queda fuera del circulo de 9 mm se pone en blanco, el fondo de los
   dos equipos. No se usa inpainting porque fuera del circulo no hay dato que reconstruir.
"""
import cv2
import numpy as np
from skimage import color

RADIO_MM = 4.5
CLASES = ["grados y marcas", "N/T", "OD/OS", "lupa 9 mm"]


def leer(p):
    return cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_COLOR)[..., ::-1].copy()


# ----------------------------------------------------------------------------- geometria
def geometria_orbscan(a):
    """Centro y px/mm de un mapa Orbscan, desde la grilla azul (lineas cada 1 mm)."""
    r, g, b = [a[..., c].astype(int) for c in range(3)]
    azul = (b > 200) & (b - r > 60) & (b - g > 60)
    cols = np.where(azul[:25].sum(0) > 10)[0]
    grupos = np.split(cols, np.where(np.diff(cols) > 2)[0] + 1)
    x = np.array([v.mean() for v in grupos if len(v)])
    d = np.diff(x)
    h, w = a.shape[:2]
    pxmm = float(np.median(d[d < 1.5 * np.median(d)])) if len(d) else np.nan
    if not 45 <= pxmm <= 65:           # grilla tapada por el mapa: el campo del Orbscan es de 10 mm
        pxmm = w / 10
    return dict(cx=(w - 1) / 2, cy=(h - 1) / 2, pxmm=pxmm, lado=h)


def geometria_pentacam(a):
    """Circulo de 9 mm de un mapa Pentacam: borde de la zona saturada, ajustado por minimos cuadrados."""
    sat = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)[..., 1] > 60
    sat = cv2.morphologyEx(sat.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    cs, _ = cv2.findContours(sat, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)[:, 0, :].astype(float)
    # el borde superior puede tocar el rotulo OD/OS: se usan los puntos de la mitad de abajo y los costados
    sol = np.linalg.lstsq(np.c_[2 * c, np.ones(len(c))], (c ** 2).sum(1), rcond=None)[0]
    cx, cy = sol[:2]
    R = np.sqrt(sol[2] + cx ** 2 + cy ** 2)
    return dict(cx=float(cx), cy=float(cy), pxmm=float(R / RADIO_MM), lado=a.shape[0])


def circulo(g, radio_mm=RADIO_MM, margen_px=0):
    Y, X = np.mgrid[:int(g["lado"]), :int(g["lado"])]
    return (X - g["cx"]) ** 2 + (Y - g["cy"]) ** 2 <= (radio_mm * g["pxmm"] - margen_px) ** 2


# ----------------------------------------------------------------------------- deteccion
def pixeles_texto(a, L_max=60, croma_max=18):
    """Pixeles oscuros y casi sin color: texto, numeros, letras y marcas de los ejes."""
    lab = color.rgb2lab(a)
    return (lab[..., 0] < L_max) & (np.hypot(lab[..., 1], lab[..., 2]) < croma_max)


def clasificar(equipo, x, y, w, h, lado):
    xc, yc = (x + w / 2) / lado, (y + h / 2) / lado
    if equipo == "orb":
        if yc > 0.86 and (xc < 0.16 or xc > 0.84) and h > 0.05 * lado:
            return "N/T"
        return "grados y marcas"
    if yc < 0.2 and xc > 0.7 and h > 0.055 * lado:
        return "OD/OS"
    if yc < 0.25 and xc < 0.3:
        return "lupa 9 mm"
    if yc > 0.85 and (xc < 0.15 or xc > 0.85) and h > 0.035 * lado:
        return "N/T"
    return "grados y marcas"


def detectar(a, equipo, g=None, margen_px=None):
    """Rotulos fuera del circulo de 9 mm. Devuelve la geometria, la mascara y las cajas clasificadas."""
    if g is None:
        g = geometria_orbscan(a) if equipo == "orb" else geometria_pentacam(a)
    if margen_px is None:
        margen_px = 0 if equipo == "orb" else 2
    fuera = ~circulo(g, margen_px=margen_px)
    txt = pixeles_texto(a) & fuera
    n, lab, st, _ = cv2.connectedComponentsWithStats(txt.astype(np.uint8), connectivity=8)
    area_min = 4 if equipo == "kag" else 8
    cajas = []
    masc = np.zeros(txt.shape, bool)
    for i in range(1, n):
        x, y, w, h, ar = st[i]
        if ar < area_min:
            continue
        cajas.append(dict(x=int(x), y=int(y), w=int(w), h=int(h), area=int(ar),
                          clase=clasificar(equipo, x, y, w, h, a.shape[0])))
        masc |= lab == i
    return g, masc, cajas


def eliminar(a, g, margen_px=0):
    """Pone en blanco todo lo que esta fuera del circulo de 9 mm."""
    out = a.copy()
    out[~circulo(g, margen_px=margen_px)] = 255
    return out


def sacar_solo_rotulos(a, masc, dil=2):
    """Pinta de blanco solo los pixeles de rotulo (dilatados), sin tocar el resto de la periferia."""
    m = cv2.dilate(masc.astype(np.uint8), np.ones((2 * dil + 1, 2 * dil + 1), np.uint8)).astype(bool)
    out = a.copy()
    out[m] = 255
    return out
