"""Control de sesgo por rotulos con un modelo VIEJO entrenado con los rotulos visibles.

Modelo: ConvNeXt-Tiny (timm ``convnext_tiny``) con fine-tuning completo y cabeza Dropout + Linear,
un checkpoint por mapa (experimentos CAB_cnxt_<mapa>_<aug>_f<k>_frac20 de pesos/02_backbone/ckpt):
Anterior (fold 1, con aumentos), Axial (fold 2) y Pachymetry (fold 3). No hay mapa Posterior ni
archivos res/, asi que no hay fusion ni umbral calibrado: se usa tau = 0,5.

Se usan los mismos 20 ojos de test de CornOrb que en exp_orbscan.py (elegir_ojos) y el mismo
preprocesamiento de modelo_pfi.a_entrada (redimension a 240 px, recorte central de 224 px,
normalizacion de ImageNet) con una sola diferencia: las letras N/T NO se tapan (tn=False), porque
este modelo se entreno con ellas visibles. Los ojos izquierdos (OS) se espejan igual que en el
pipeline del PFI, que lo hacia antes de pasar la imagen al modelo (ESPEJAR = True). Como no hay
registro del pipeline viejo, tambien se guarda la probabilidad sin espejar como control.

Para cada ojo y cada mapa:
  con_rotulos   imagen original con todos los rotulos (N/T, grados y marcas del borde);
  limpia        todo lo que esta fuera del circulo de 9 mm en blanco (rotulos.eliminar, la propuesta);
sobre las dos se calcula la probabilidad de QC y el Grad-CAM de la clase predicha (ultima etapa de
ConvNeXt, backbone.stages[-1]) y la fraccion del calor sobre los rotulos, con las mismas mascaras
del analisis previo. Ademas se ocluye (pinta de blanco) cada grupo de rotulos por separado y se
mide el cambio de probabilidad.
"""
import os
import sys
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import timm
import torch
import torch.nn as nn

import mapeo as mo
import modelo_pfi as mp
import rotulos as ro
from exp_orbscan import ORB, caja_tn, elegir_ojos

AQUI = Path(__file__).resolve().parent
CKPT = Path(os.environ.get("PESOS_CNXT", AQUI / "../../../pesos/02_backbone/ckpt")).resolve()
ARCHIVOS = {"Anterior": "CAB_cnxt_Anterior_aug_f1_frac20.pth",
            "Axial": "CAB_cnxt_Axial_noaug_f2_frac20.pth",
            "Pachymetry": "CAB_cnxt_Pachymetry_noaug_f3_frac20.pth"}
MAPAS = list(ARCHIVOS)
TAU = 0.5
ESPEJAR = True
SAL = AQUI / "resultados" / "rotulado_convnext"
IMG = AQUI.parents[1] / "01_informe_explicativo" / "img" / "tf" / "modelo_entrenado_con_rotulos"


# ----------------------------------------------------------------------------- modelo
def modelo(m):
    """ConvNeXt-Tiny ajustado de un mapa, envuelto en modelo_pfi.ModeloMapa (prob y gradcam)."""
    sd = torch.load(CKPT / ARCHIVOS[m], map_location="cpu")
    bb = timm.create_model("convnext_tiny", pretrained=False, num_classes=0)
    bb.load_state_dict({k[len("backbone."):]: v for k, v in sd.items() if k.startswith("backbone.")}, strict=True)
    bb = bb.to(mp.DEVICE).eval()
    for p in bb.parameters():
        p.requires_grad_(False)
    cab = nn.Sequential(nn.Dropout(0.3), nn.Linear(bb.num_features, 1))
    cab.load_state_dict({k[len("head."):]: v.float() for k, v in sd.items() if k.startswith("head.")}, strict=True)
    return mp.ModeloMapa(bb, m, cabezas=[cab.to(mp.DEVICE).eval()])


# ----------------------------------------------------------------------------- rotulos por grupo
def grupos_rotulos(a, masc, g, eye_red):
    """Separa la mascara de rotulos en grupos: N/T por lado y grados por sector (en el marco de la red)."""
    n, lab, st, cen = cv2.connectedComponentsWithStats(masc.astype(np.uint8), connectivity=8)
    lado = a.shape[0]
    w = a.shape[1]
    G = {k: np.zeros(masc.shape, bool) for k in
         ["N/T izquierda", "N/T derecha", "grados arriba", "grados abajo", "grados izquierda", "grados derecha"]}
    for i in range(1, n):
        x, y, bw, bh, _ = st[i]
        cx, cy = cen[i]
        if eye_red == "OS":                      # lado en la imagen espejada que ve la red
            cx = w - 1 - cx
        clase = ro.clasificar("orb", x, y, bw, bh, lado)
        if clase == "N/T":
            G["N/T izquierda" if cx < w / 2 else "N/T derecha"] |= lab == i
        else:
            dx, dy = cx - g["cx"], cy - g["cy"]
            if abs(dx) >= abs(dy):
                G["grados derecha" if dx > 0 else "grados izquierda"] |= lab == i
            else:
                G["grados abajo" if dy > 0 else "grados arriba"] |= lab == i
    G["N/T"] = G["N/T izquierda"] | G["N/T derecha"]
    G["grados y marcas"] = masc & ~G["N/T"]
    G["todos"] = masc
    return G


def fraccion(cam, m):
    s = cam.sum()
    return float((cam * m).sum() / s) if s > 0 else np.nan


def dil(m, k=9):
    return cv2.dilate(m.astype(np.uint8), np.ones((k, k), np.uint8)) > 0


# ----------------------------------------------------------------------------- experimento
def correr():
    SAL.mkdir(parents=True, exist_ok=True)
    md = {m: modelo(m) for m in MAPAS}
    filas, occ, cams = [], [], {}
    for k, y in elegir_ojos():
        k = str(k)
        pc, eye = k.rsplit("_", 1)
        er = eye if ESPEJAR else "OD"
        for m in MAPAS:
            a = ro.leer(ORB / pc / eye / f"{pc}_{eye}_{m}.png")
            g, masc, cajas = ro.detectar(a, "orb")
            tn = caja_tn(a.shape)
            G = grupos_rotulos(a, masc, g, er)
            xr = mp.a_entrada(a, er, tn=False)                      # con rotulos
            xl = mp.a_entrada(ro.eliminar(a, g), er, tn=False)      # limpia (propuesta)
            pr, pl = md[m].prob(xr), md[m].prob(xl)
            p_tn = md[m].prob(mp.a_entrada(a, er, tn=True))          # entrada del PFI (N/T tapadas)
            p_sinesp = md[m].prob(mp.a_entrada(a, "OD", tn=False))   # control: sin espejar
            p_fc = md[m].prob(mp.a_entrada(mo.orbscan_limpio(a, m, eye), "OD"))  # formato comun (parte 3)
            pred_r, pred_l = int(pr >= TAU), int(pl >= TAU)
            cr, cl = md[m].gradcam(xr, pred_r), md[m].gradcam(xl, pred_l)
            # mascaras en el marco de la red (224 px), como en exp_orbscan.py
            M = {"rotulos_pfi": mp.mascara_a_entrada(dil(masc & ~tn), er),   # misma mascara que el PFI
                 "rotulos": mp.mascara_a_entrada(dil(masc), er),
                 "nt": mp.mascara_a_entrada(dil(G["N/T"]), er),
                 "grados": mp.mascara_a_entrada(dil(G["grados y marcas"]), er),
                 "caja_tn": mp.mascara_a_entrada(tn, er),
                 "fuera": mp.mascara_a_entrada(~ro.circulo(g), er)}
            f = dict(ojo=k, real=y, mapa=m, ojo_lado=eye, p_con_rotulos=pr, p_limpia=pl, p_tn_tapadas=p_tn,
                     p_sin_espejar=p_sinesp, p_formato_comun=p_fc, pred_con_rotulos=pred_r, pred_limpia=pred_l,
                     tau=TAU, n_rotulos=len(cajas), n_nt=sum(c["clase"] == "N/T" for c in cajas))
            for v, cam in (("con", cr), ("limpia", cl)):
                for n_, msk in M.items():
                    f[f"calor_{n_}_{v}"] = fraccion(cam, msk)
                iy, ix = np.unravel_index(np.argmax(cam), cam.shape)
                f[f"pico_fuera_{v}"] = bool(M["fuera"][iy, ix])
                f[f"pico_rotulos_{v}"] = bool(M["rotulos"][iy, ix])
            for n_, msk in M.items():
                f[f"area_{n_}"] = float(msk.mean())
            filas.append(f)
            for grupo, msk in G.items():
                if not msk.any():
                    continue
                po = md[m].prob(mp.a_entrada(ro.sacar_solo_rotulos(a, msk), er, tn=False))
                occ.append(dict(ojo=k, real=y, mapa=m, grupo=grupo, pix=int(msk.sum()), p_con_rotulos=pr,
                                p_ocluido=po, caida=pr - po, cambia_pred=int(po >= TAU) != pred_r))
            occ.append(dict(ojo=k, real=y, mapa=m, grupo="caja N/T (como PFI)", pix=int(tn.sum()), p_con_rotulos=pr,
                            p_ocluido=p_tn, caida=pr - p_tn, cambia_pred=int(p_tn >= TAU) != pred_r))
            c = f"{k}|{m}"
            cams[f"{c}|cam_con"], cams[f"{c}|cam_limpia"] = cr.astype(np.float16), cl.astype(np.float16)
            cams[f"{c}|x_con"], cams[f"{c}|x_limpia"] = xr, xl
            cams[f"{c}|rot"] = M["rotulos"]
            print(k, m, f"p {pr:.3f} -> {pl:.3f}", f"calor rot {f['calor_rotulos_con']:.3f}", flush=True)
    df, do = pd.DataFrame(filas), pd.DataFrame(occ)
    df.to_csv(SAL / "explicabilidad.csv", index=False)
    do.to_csv(SAL / "oclusion.csv", index=False)
    np.savez_compressed(SAL / "cams.npz", **cams)
    return df, do


def resumir(df, do):
    """Tablas resumen por mapa, comparadas con el modelo del PFI (orbscan_explicabilidad.csv)."""
    from sklearn.metrics import roc_auc_score
    pfi = pd.read_csv(AQUI / "resultados" / "orbscan_explicabilidad.csv")
    filas = []
    for m, g in df.groupby("mapa", sort=False):
        q = pfi[pfi.mapa == m]
        r = dict(mapa=m)
        for v, col in (("con", "p_con_rotulos"), ("limpia", "p_limpia"), ("tn_tapadas", "p_tn_tapadas"),
                       ("sin_espejar", "p_sin_espejar"), ("formato_comun", "p_formato_comun")):
            r[f"auc_{v}"] = roc_auc_score(g.real, g[col])
            r[f"aciertos_{v}"] = int(((g[col] >= TAU).astype(int) == g.real).sum())
        r["p_qc_con_media_QC"] = g[g.real == 1].p_con_rotulos.mean()
        r["p_qc_limpia_media_QC"] = g[g.real == 1].p_limpia.mean()
        r["p_qc_con_media_N"] = g[g.real == 0].p_con_rotulos.mean()
        r["p_qc_limpia_media_N"] = g[g.real == 0].p_limpia.mean()
        r["abs_dp_limpia"] = (g.p_con_rotulos - g.p_limpia).abs().mean()
        r["cambios_pred_limpia"] = int((g.pred_con_rotulos != g.pred_limpia).sum())
        for c in ["calor_rotulos_pfi_con", "calor_rotulos_con", "calor_nt_con", "calor_grados_con", "calor_fuera_con",
                  "calor_rotulos_limpia", "calor_fuera_limpia", "area_rotulos_pfi", "area_rotulos", "area_nt",
                  "area_fuera", "pico_fuera_con", "pico_rotulos_con", "pico_fuera_limpia"]:
            r[c] = g[c].mean()
        r["pfi_calor_rotulos"] = q.calor_rotulos.mean()
        r["pfi_calor_fuera"] = q.calor_fuera.mean()
        r["pfi_pico_fuera"] = q.pico_fuera.mean()
        r["pfi_auc_original"] = roc_auc_score(q.real, q.p_original)
        r["pfi_auc_propuesta"] = roc_auc_score(q.real, q.p_propuesta)
        filas.append(r)
    res = pd.DataFrame(filas)
    res.to_csv(SAL / "resumen_por_mapa.csv", index=False)
    oc = do.groupby(["mapa", "grupo"], sort=False).agg(caida_media=("caida", "mean"),
                                                         caida_abs_media=("caida", lambda s: s.abs().mean()),
                                                         caida_abs_max=("caida", lambda s: s.abs().max()),
                                                         cambios_pred=("cambia_pred", "sum"),
                                                         n=("caida", "size")).reset_index()
    oc.to_csv(SAL / "oclusion_resumen.csv", index=False)
    return res, oc


# ----------------------------------------------------------------------------- figuras
def figuras(df, do):
    import matplotlib.pyplot as plt
    import figuras_tf as ft                       # estilo de docs/estilo_figuras.md (rcParams, guardar, calor)
    IMG.mkdir(parents=True, exist_ok=True)
    ft.IMG = IMG                                  # guardar() escribe en la carpeta nueva, no en img/tf
    z = np.load(SAL / "cams.npz")
    d = df.set_index(["ojo", "mapa"])
    ANCHO, coma, NOMBRE = ft.ANCHO, ft.coma, ft.NOMBRE

    # 1) antes y despues: para cada mapa, el ojo con mas calor sobre los rotulos
    casos = [(df[df.mapa == m].sort_values("calor_rotulos_con").ojo.iloc[-1], m) for m in MAPAS]
    casos.append(("9KKWQ_OS", "Pachymetry"))     # el mismo ojo de la figura 2_gradcam_orbscan del PFI
    fig, axs = plt.subplots(len(casos), 4, figsize=(ANCHO, len(casos) * ANCHO / 4 + 0.35 * len(casos)))
    letras = iter("abcdefghijklmnopqrstuvwxyz")
    for i, (k, m) in enumerate(casos):
        r = d.loc[(k, m)]
        c = f"{k}|{m}"
        clase = "QC" if r.real == 1 else "normal"
        axs[i, 0].imshow(z[f"{c}|x_con"]); ft.sin_ejes(axs[i, 0], f"({next(letras)}) {k}, {clase}")
        ft.calor(axs[i, 1], z[f"{c}|x_con"], z[f"{c}|cam_con"],
                 f"({next(letras)}) $p$ = {coma(r.p_con_rotulos)}, {coma(100 * r.calor_rotulos_con, 0)} %")
        axs[i, 2].imshow(z[f"{c}|x_limpia"]); ft.sin_ejes(axs[i, 2], f"({next(letras)}) limpia")
        ft.calor(axs[i, 3], z[f"{c}|x_limpia"], z[f"{c}|cam_limpia"], f"({next(letras)}) $p$ = {coma(r.p_limpia)}")
        axs[i, 0].set_ylabel(NOMBRE[m])
    for j, t in enumerate(["Con rótulos", "Grad-CAM con rótulos", "Limpia", "Grad-CAM limpia"]):
        axs[0, j].set_title(t)
    fig.subplots_adjust(left=0.04, right=0.99, top=0.97, bottom=0.04, wspace=0.04, hspace=0.3)
    ft.guardar(fig, "antes_despues_gradcam", dpi=250)

    # 2) mismos tres ojos que 2_gradcam_orbscan: PFI frente al modelo entrenado con rotulos
    zp = np.load(AQUI / "datos" / "orbscan_cams.npz")
    pfi = pd.read_csv(AQUI / "resultados" / "orbscan_explicabilidad.csv").set_index(["ojo", "mapa"])
    ojos, m = ["9KKWQ_OS", "NSZFS_OS", "3E132_OS"], "Pachymetry"
    fig, axs = plt.subplots(3, 3, figsize=(ANCHO, ANCHO + 0.9))
    for j, k in enumerate(ojos):
        c, r, q = f"{k}|{m}", d.loc[(k, m)], pfi.loc[(k, m)]
        ft.calor(axs[0, j], zp[f"{c}|x0"], zp[c], f"({'abc'[j]}) $p$ = {coma(q.p_original)}, "
                                                  f"{coma(100 * q.calor_rotulos, 0)} %")
        ft.calor(axs[1, j], z[f"{c}|x_con"], z[f"{c}|cam_con"], f"({'def'[j]}) $p$ = {coma(r.p_con_rotulos)}, "
                                                                f"{coma(100 * r.calor_rotulos_con, 0)} %")
        ft.calor(axs[2, j], z[f"{c}|x_limpia"], z[f"{c}|cam_limpia"], f"({'ghi'[j]}) $p$ = {coma(r.p_limpia)}")
        axs[0, j].set_title(f"{k}, {'QC' if r.real == 1 else 'normal'}")
    for i, t in enumerate(["PFI (ResNet50)", "ConvNeXt, con rótulos", "ConvNeXt, limpia"]):
        axs[i, 0].set_ylabel(t)
    fig.subplots_adjust(left=0.05, right=0.99, top=0.96, bottom=0.04, wspace=0.04, hspace=0.25)
    ft.guardar(fig, "pfi_vs_convnext_paquimetria", dpi=250)

    # 3) resumen: fraccion del calor sobre los rotulos y fuera de 9 mm, por mapa y modelo
    q = pfi.reset_index()
    series = [("PFI, N/T tapadas", q, "calor_rotulos", "calor_fuera", "#bbbbbb"),
              ("ConvNeXt, con rótulos", df, "calor_rotulos_con", "calor_fuera_con", "#cc3311"),
              ("ConvNeXt, limpia", df, "calor_rotulos_limpia", "calor_fuera_limpia", "#0077bb")]
    fig, axs = plt.subplots(1, 2, figsize=(ANCHO, 0.45 * ANCHO), sharey=True)
    xs = np.arange(len(MAPAS))
    bw = 0.26
    for ax, (cual, area, et) in zip(axs, [(2, "area_rotulos", "(a) calor sobre los rótulos"),
                                          (3, "area_fuera", "(b) calor fuera del círculo de 9 mm")]):
        for s, (nom, t, cr, cf, col) in enumerate(series):
            col_ = (cr, cf)[cual - 2]
            v = [t[t.mapa == m][col_].values for m in MAPAS]
            ax.bar(xs + (s - 1) * bw, [np.nanmean(u) for u in v], bw, color=col, label=nom, zorder=2)
            for i_, u in enumerate(v):
                ax.plot(np.full(len(u), xs[i_] + (s - 1) * bw), u, ".", ms=2.5, color="k", alpha=0.5, zorder=3)
        ar = [df[df.mapa == m][area].mean() for m in MAPAS]
        for i_, a_ in enumerate(ar):
            ax.plot([xs[i_] - 1.5 * bw, xs[i_] + 1.5 * bw], [a_, a_], "k--", lw=0.8, zorder=4,
                    label="área de la región" if i_ == 0 else None)
        ax.set_xticks(xs, [NOMBRE[m] for m in MAPAS])
        ax.set_xlabel(et)
        ax.grid(axis="y", zorder=0)
    axs[0].set_ylabel("Fracción del calor")
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h[1:] + h[:1], l[1:] + l[:1], loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.5, -0.02),
               handlelength=1.2, columnspacing=1.5)
    fig.subplots_adjust(left=0.09, right=0.99, top=0.98, bottom=0.36, wspace=0.06)
    ft.guardar(fig, "resumen_calor_rotulos")

    # 4) probabilidad con y sin rotulos, y caida al ocluir cada grupo de rotulos
    fig, axs = plt.subplots(1, 2, figsize=(ANCHO, 0.48 * ANCHO), gridspec_kw=dict(width_ratios=[1, 1.5]))
    ax = axs[0]
    mk = {"Anterior": "o", "Axial": "s", "Pachymetry": "^"}
    for m in MAPAS:
        for yv, col in ((0, "#0077bb"), (1, "#cc3311")):
            g = df[(df.mapa == m) & (df.real == yv)]
            ax.scatter(g.p_con_rotulos, g.p_limpia, s=14, marker=mk[m], fc="none", ec=col, lw=0.8)
    ax.plot([0, 1], [0, 1], "k:", lw=0.8)
    ax.axhline(TAU, color="k", lw=0.5); ax.axvline(TAU, color="k", lw=0.5)
    ax.set_xlim(-0.02, 1.02); ax.set_ylim(-0.02, 1.02); ax.set_aspect("equal")
    ax.set_xlabel("(a) $p$ con rótulos"); ax.set_ylabel("$p$ limpia")
    from matplotlib.lines import Line2D
    ax.legend(handles=[Line2D([], [], ls="", marker=mk[m], mfc="none", mec="k", label=NOMBRE[m]) for m in MAPAS] +
              [Line2D([], [], ls="", marker="o", mfc="none", mec=c, label=n) for n, c in (("normal", "#0077bb"),
                                                                                         ("QC", "#cc3311"))],
              fontsize=8, loc="upper left", frameon=False, handletextpad=0.1, borderaxespad=0.1)
    ax = axs[1]
    gr = ["todos", "N/T", "grados y marcas", "grados arriba", "grados abajo", "grados izquierda", "grados derecha"]
    cols = {"Anterior": "#009988", "Axial": "#ee7733", "Pachymetry": "#cc3311"}
    yy = np.arange(len(gr))
    for s, m in enumerate(MAPAS):
        t = do[do.mapa == m].groupby("grupo").caida.apply(lambda u: u.abs().mean()).reindex(gr)
        ax.barh(yy + (s - 1) * 0.27, t.values, 0.27, color=cols[m], label=NOMBRE[m], zorder=2)
    ax.set_yticks(yy, gr); ax.invert_yaxis()
    ax.set_xlabel(r"(b) $|\Delta p|$ medio al ocluir")
    ax.grid(axis="x", zorder=0)
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    fig.subplots_adjust(left=0.08, right=0.99, top=0.98, bottom=0.15, wspace=0.55)
    ft.guardar(fig, "probabilidad_y_oclusion")


if __name__ == "__main__":
    if "--figuras" in sys.argv:
        df, do = pd.read_csv(SAL / "explicabilidad.csv"), pd.read_csv(SAL / "oclusion.csv")
    else:
        df, do = correr()
    res, oc = resumir(df, do)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 60)
    print(res.round(3).T)
    print(oc.round(3))
    figuras(df, do)
