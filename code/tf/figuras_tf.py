"""Figuras del informe del TF (partes 2 y 3), con la regla de docs/estilo_figuras.md.

Usa los resultados que dejan exp_orbscan.py, exp_pentacam.py y exp_formato_comun.py, y guarda
cada figura en PDF en img/tf/, al ancho que ocupa en el informe.
"""
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch, Rectangle, Circle
from matplotlib.transforms import Bbox

import mapeo as mo
import modelo_pfi as mp
import rotulos as ro

AQUI = Path(__file__).resolve().parent
ORB = AQUI / "datos" / "zenodo" / "ORBSCAN_Dataset"
SAL = AQUI / "resultados"
IMG = AQUI.parents[1] / "01_informe_explicativo" / "img" / "tf"
IMG.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
    "mathtext.fontset": "stix", "grid.alpha": 0.4,
    "font.size": 11, "axes.labelsize": 11, "axes.titlesize": 11,
    "xtick.labelsize": 11, "ytick.labelsize": 11, "legend.fontsize": 11,
    "figure.dpi": 120, "savefig.dpi": 300, "savefig.format": "pdf",
})
ANCHO = 469.47049 / 72.27
COLOR_CLASE = {"grados y marcas": "#cc3311", "N/T": "#0077bb", "OD/OS": "#ee7733", "lupa 9 mm": "#009988"}
NOMBRE = {"Anterior": "Elevación anterior", "Axial": "Axial", "Pachymetry": "Paquimetría", "Posterior": "Elevación posterior"}


def coma(v, d=2):
    return f"{v:.{d}f}".replace(".", ",")


def guardar(fig, nombre, dpi=300):
    """PDF con el ancho completo de la figura; solo se recorta el blanco de arriba y de abajo."""
    fig.canvas.draw()
    tb = fig.get_tightbbox(fig.canvas.get_renderer())
    bb = Bbox([[0, max(tb.y0 - 0.03, 0)], [fig.get_figwidth(), min(tb.y1 + 0.03, fig.get_figheight())]])
    fig.savefig(IMG / f"{nombre}.pdf", bbox_inches=bb, dpi=dpi)
    plt.close(fig)
    print("guardada", nombre)


def sin_ejes(ax, etiqueta=None):
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    if etiqueta:
        ax.set_xlabel(etiqueta)


def leer_orb(k, m):
    pc, eye = k.rsplit("_", 1)
    return ro.leer(ORB / pc / eye / f"{pc}_{eye}_{m}.png"), eye


def leer_kag(i, m):
    r = mo.kag.set_index("id").loc[i]
    return mo.leer(mo.ruta_kag(r, mo.EQUIV[m])), r.eye


def calor(ax, x, cam, etiqueta=None, contorno=None):
    """Grad-CAM sobre la entrada en gris, para que el pseudocolor del mapa no se confunda con el calor."""
    ax.imshow(x.mean(2), cmap="gray", vmin=0, vmax=255)
    ax.imshow(cam.astype(float), cmap="jet", alpha=0.45, vmin=0, vmax=1)
    if contorno is not None:
        ax.contour(contorno.astype(float), levels=[0.5], colors="white", linewidths=0.6)
    sin_ejes(ax, etiqueta)


# ----------------------------------------------------------------------------- parte 2
def fig_deteccion():
    """Rotulos detectados y clasificados en un mapa de cada equipo."""
    casos = [("orb", "9KKWQ_OS", "Pachymetry", "(a) Orbscan, paquimetría"),
             ("kag", "Test/KCN_17", "Pachymetry", "(b) Pentacam, paquimetría")]
    fig, axs = plt.subplots(1, 2, figsize=(ANCHO, ANCHO / 2 + 0.6))
    for ax, (eq, k, m, et) in zip(axs, casos):
        a, _ = leer_orb(k, m) if eq == "orb" else leer_kag(k, m)
        g, _, cajas = ro.detectar(a, eq)
        ax.imshow(a)
        for c in cajas:
            ax.add_patch(Rectangle((c["x"] - 1, c["y"] - 1), c["w"] + 1, c["h"] + 1, fill=False,
                                   ec=COLOR_CLASE[c["clase"]], lw=0.7))
        ax.add_patch(Circle((g["cx"], g["cy"]), 4.5 * g["pxmm"], fill=False, ec="k", lw=0.8, ls="--"))
        sin_ejes(ax, et)
    fig.legend(handles=[Patch(fc="none", ec=c, label=n) for n, c in COLOR_CLASE.items()],
               loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.02), handlelength=1.2)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.17, wspace=0.04)
    guardar(fig, "2_deteccion", dpi=250)


def fig_gradcam_orbscan():
    """Grad-CAM del modelo del PFI en tres paquimetrias Orbscan con calor sobre los grados del borde."""
    z = np.load(AQUI / "datos" / "orbscan_cams.npz")
    d = pd.read_csv(SAL / "orbscan_explicabilidad.csv").set_index(["ojo", "mapa"])
    ojos = ["9KKWQ_OS", "NSZFS_OS", "3E132_OS"]
    fig, axs = plt.subplots(2, 3, figsize=(ANCHO, 2 * ANCHO / 3 + 0.75))
    for j, k in enumerate(ojos):
        m = "Pachymetry"
        r = d.loc[(k, m)]
        x, cam, rot = z[f"{k}|{m}|x0"], z[f"{k}|{m}"], z[f"{k}|{m}|rot"]
        clase = "QC" if r.real == 1 else "normal"
        axs[0, j].imshow(x)
        sin_ejes(axs[0, j], f"({'abc'[j]}) {k}, {clase}")
        calor(axs[1, j], x, cam, f"({'def'[j]}) $p$ = {coma(r.p_original)} → {coma(r.p_sin_marcas)}")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.07, wspace=0.04, hspace=0.2)
    guardar(fig, "2_gradcam_orbscan", dpi=250)


def fig_antes_despues():
    """Antes y despues de eliminar los rotulos, tres mapas de cada equipo."""
    casos = {"orbscan": [("9KKWQ_OS", "Pachymetry"), ("NSZFS_OS", "Axial"), ("WCV5B_OD", "Posterior")],
             "pentacam": [("Test/KCN_17", "Pachymetry"), ("Test/NOR_35", "Axial"), ("Test/KCN_27", "Anterior")]}
    for eq, lista in casos.items():
        fig, axs = plt.subplots(2, 3, figsize=(ANCHO, 2 * ANCHO / 3 + 0.75))
        for j, (k, m) in enumerate(lista):
            a, _ = leer_orb(k, m) if eq == "orbscan" else leer_kag(k, m)
            e = "orb" if eq == "orbscan" else "kag"
            g = ro.geometria_orbscan(a) if e == "orb" else ro.geometria_pentacam(a)
            b = ro.eliminar(a, g, 0 if e == "orb" else 2)
            axs[0, j].imshow(a); sin_ejes(axs[0, j], f"({'abc'[j]}) {NOMBRE[m]}, antes")
            axs[1, j].imshow(b); sin_ejes(axs[1, j], f"({'def'[j]}) {NOMBRE[m]}, después")
        fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.07, wspace=0.04, hspace=0.2)
        guardar(fig, f"2_antes_despues_{eq}", dpi=250)


# ----------------------------------------------------------------------------- parte 3
def fig_formato_comun():
    """Un queratocono Pentacam convertido y un queratocono Orbscan llevado al mismo formato."""
    a, eye = leer_kag("Test/KCN_17", "Pachymetry")
    o, eo = leer_orb("9KKWQ_OS", "Pachymetry")
    paneles = [(a, "(a) Pentacam original"), (mo.pentacam_a_orbscan(a, "Pachymetry", eye), "(b) Pentacam convertido"),
               (o, "(c) Orbscan original"), (mo.orbscan_limpio(o, "Pachymetry", eo), "(d) Orbscan limpio")]
    fig, axs = plt.subplots(1, 4, figsize=(ANCHO, ANCHO / 4 + 0.35))
    for ax, (im, et) in zip(axs, paneles):
        ax.imshow(im); sin_ejes(ax, et)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.12, wspace=0.05)
    guardar(fig, "3_formato_comun", dpi=250)


def confusiones():
    """Matrices de confusion de la fusion para el modelo del PFI y para la ultima capa reentrenada."""
    p = pd.read_csv(SAL / "pentacam_validacion.csv")
    pfi = p.groupby(["caso", "real", "version"]).p.mean().reset_index().rename(columns={"p": "p_fusion"})
    pfi["pred"] = (pfi.p_fusion >= mp.TAU["fusion"]).astype(int)
    re = pd.read_csv(SAL / "formato_comun_pentacam.csv")
    out = {}
    for nombre, df in (("PFI", pfi), ("Reentrenada", re)):
        for v, g in df.groupby("version"):
            cm = np.zeros((2, 2), int)
            for yr, yp in zip(g.real, g.pred):
                cm[yr, yp] += 1
            out[(nombre, v)] = cm
    return out


def fig_confusion():
    cms = confusiones()
    versiones = [("crudo", "crudo"), ("sin_rotulos", "sin rótulos"), ("convertido", "convertido")]
    fig, axs = plt.subplots(2, 3, figsize=(0.8 * ANCHO, 0.8 * ANCHO * 2 / 3 + 0.5))
    letras = iter("abcdef")
    for i, nombre in enumerate(("PFI", "Reentrenada")):
        for j, (v, et) in enumerate(versiones):
            ax, cm = axs[i, j], cms[(nombre, v)]
            ax.imshow(cm, cmap="Blues", vmin=0, vmax=10)
            for (r, c), n in np.ndenumerate(cm):
                ax.text(c, r, str(n), ha="center", va="center", color="white" if n > 6 else "black")
            ax.set_xticks([0, 1], ["N", "QC"]); ax.set_yticks([0, 1], ["N", "QC"] if j == 0 else [])
            ax.tick_params(length=0)
            ax.set_xlabel(f"({next(letras)}) {et}")
            if j == 0:
                ax.set_ylabel("PFI" if nombre == "PFI" else "Reentrenada")
    fig.subplots_adjust(left=0.12, right=0.99, top=0.99, bottom=0.1, wspace=0.15, hspace=0.4)
    guardar(fig, "3_confusion")


def fig_gradcam_pentacam(caso="Test/KCN_17"):
    """Grad-CAM de un queratocono convertido que los dos modelos clasifican como normal."""
    zp = np.load(AQUI / "datos" / "pentacam_cams.npz")
    zf = np.load(AQUI / "datos" / "formato_comun_cams.npz")
    pp = pd.read_csv(SAL / "pentacam_validacion.csv")
    pp = pp[(pp.caso == caso) & (pp.version == "convertido")].set_index("mapa").p
    pr = pd.read_csv(SAL / "formato_comun_pentacam.csv")
    pr = pr[(pr.caso == caso) & (pr.version == "convertido")].iloc[0]
    c = caso.replace("/", "~")
    fig, axs = plt.subplots(2, 4, figsize=(ANCHO, ANCHO / 2 + 0.75))
    letras = iter("abcdefgh")
    for j, m in enumerate(mp.MAPAS):
        x = zp[f"{c}|{m}|convertido|x"]
        calor(axs[0, j], x, zp[f"{c}|{m}"], f"({next(letras)}) $p$ = {coma(pp[m])}")
    for j, m in enumerate(mp.MAPAS):
        x = zp[f"{c}|{m}|convertido|x"]
        calor(axs[1, j], x, zf[f"{c}|{m}"], f"({next(letras)}) $p$ = {coma(pr[f'p_{m}'])}")
    for j, m in enumerate(mp.MAPAS):
        axs[0, j].set_title(NOMBRE[m], fontsize=11)
    axs[0, 0].set_ylabel("PFI"); axs[1, 0].set_ylabel("Reentrenada")
    fig.subplots_adjust(left=0.04, right=0.99, top=0.93, bottom=0.07, wspace=0.04, hspace=0.25)
    guardar(fig, "3_gradcam_pentacam", dpi=250)


def copiar_prototipo():
    """Figuras del prototipo que pasan al informe tal como estan (PNG)."""
    for n in ["1a_muestreo", "1b_cadena", "1e_luminancia", "paletas", "0_escalas_pentacam", "3_escala_orbscan",
              "3_vinculos_paquimetria", "3_escalas_tres", "3_validacion", "3_vinculos_todos"]:
        shutil.copy2(AQUI.parents[1] / "docs" / "figuras" / f"{n}.png", IMG / f"{n}.png")


if __name__ == "__main__":
    copiar_prototipo()
    fig_deteccion()
    fig_gradcam_orbscan()
    fig_antes_despues()
    fig_formato_comun()
    fig_confusion()
    fig_gradcam_pentacam()
    for k, v in confusiones().items():
        print(k, v.tolist())
