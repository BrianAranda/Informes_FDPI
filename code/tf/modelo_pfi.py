"""Inferencia y Grad-CAM con el modelo del PFI (KERALYTIX), sin reentrenar.

Modelo: ResNet50 preentrenada en ImageNet y congelada, con una capa lineal entrenada por mapa
(transfer learning, experimentos CAB_rn50_<mapa> del notebook 02_Analisis_BackBone). Cada mapa
tiene 5 modelos, uno por fold. La probabilidad de un mapa es el promedio de los 5 folds y la
fusion es el promedio de los 4 mapas, con el umbral tau calibrado en validacion (OOF).

El preprocesamiento es el mismo del entrenamiento: esquinas inferiores (letras T/N) tapadas
con blanco, ojos izquierdos (OS) espejados, redimension a 240 px y recorte central de 224 px.
"""
import json
import math
import os
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import timm
from PIL import Image

AQUI = Path(__file__).resolve().parent
PESOS = Path(os.environ.get("PESOS_PFI", AQUI / "../../../pesos/02_backbone_v2")).resolve()
BACKBONE = "resnet50.a1_in1k"
SIZE = 224
PRE = int(round(SIZE * 1.07))          # 240 px antes del recorte central
MAPAS = ["Anterior", "Axial", "Pachymetry", "Posterior"]
FOLDS = [1, 2, 3, 4, 5]
TAG = "_frac20"
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
MARCA_X, MARCA_Y = 0.10, 0.11          # fraccion tapada en cada esquina inferior (letras T/N)


def res(exp_id):
    return json.loads((PESOS / "res" / f"{exp_id}{TAG}.json").read_text(encoding="utf-8"))


TAU = {m: res(f"CAB_rn50_{m}")["oof"]["tau"] for m in MAPAS}
TAU["fusion"] = res("CAB_rn50_fusion")["oof"]["tau"]


# ----------------------------------------------------------------------------- preprocesamiento
def tapar_tn(a):
    """Tapa con blanco las esquinas inferiores, como ORBSCAN_Dataset_modificado."""
    a = a.copy()
    h, w = a.shape[:2]
    bw, bh = int(math.ceil(MARCA_X * w)), int(math.ceil(MARCA_Y * h))
    a[h - bh:, :bw] = 255
    a[h - bh:, w - bw:] = 255
    return a


def a_entrada(a, eye, tn=True):
    """Imagen RGB (uint8) -> imagen de 224 px tal como la ve la red (sin normalizar)."""
    if tn:
        a = tapar_tn(a)
    im = Image.fromarray(a)
    if eye == "OS":
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    im = im.resize((PRE, PRE), Image.BILINEAR)
    o = (PRE - SIZE) // 2
    return np.asarray(im)[o:o + SIZE, o:o + SIZE].copy()


def mascara_a_entrada(m, eye):
    """Lleva una mascara booleana del marco de la imagen original al de la red (224 px)."""
    im = Image.fromarray(m.astype(np.uint8) * 255)
    if eye == "OS":
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    im = im.resize((PRE, PRE), Image.NEAREST)
    o = (PRE - SIZE) // 2
    return np.asarray(im)[o:o + SIZE, o:o + SIZE] > 127


# ----------------------------------------------------------------------------- modelo
class ModeloMapa:
    """Backbone congelado compartido y las 5 cabezas (una por fold) de un mapa."""

    def __init__(self, backbone, mapa, cabezas=None):
        self.backbone, self.mapa = backbone, mapa
        cfg = backbone.pretrained_cfg
        self.mean = torch.tensor(cfg["mean"]).view(1, 3, 1, 1).to(DEVICE)
        self.std = torch.tensor(cfg["std"]).view(1, 3, 1, 1).to(DEVICE)
        if cabezas is not None:                       # cabezas ya armadas (p. ej. reentrenadas)
            self.cabezas = cabezas
            return
        self.cabezas = []
        for k in FOLDS:
            sd = torch.load(PESOS / "ckpt" / f"CAB_rn50_{mapa}_f{k}{TAG}.pth", map_location=DEVICE)
            cab = nn.Sequential(nn.Dropout(0.3), nn.Linear(backbone.num_features, 1)).to(DEVICE)
            cab.load_state_dict({n.replace("head.", ""): v.float() for n, v in sd.items()})
            self.cabezas.append(cab.eval())

    @torch.no_grad()
    def vector(self, x224):
        """Vector de caracteristicas del backbone (salida del pooling, 2048 valores)."""
        f = self.backbone.forward_head(self.backbone.forward_features(self.tensor(x224)), pre_logits=True)
        return f[0].float().cpu().numpy()

    def tensor(self, x224):
        x = torch.as_tensor(np.asarray(x224), dtype=torch.float32, device=DEVICE).permute(2, 0, 1)[None] / 255
        return (x - self.mean) / self.std

    @torch.no_grad()
    def prob(self, x224):
        """Probabilidad de queratocono: promedio de los 5 folds."""
        f = self.backbone.forward_head(self.backbone.forward_features(self.tensor(x224)), pre_logits=True)
        return float(np.mean([torch.sigmoid(c(f)).item() for c in self.cabezas]))

    def gradcam(self, x224, clase):
        """Grad-CAM de la clase (1 = QC: se deriva el logit; 0 = sano: -logit), promedio de los 5 folds.

        Devuelve el mapa de 7 x 7 llevado a 224 px y normalizado entre 0 y 1."""
        cams = []
        for cab in self.cabezas:
            x = self.tensor(x224).requires_grad_(True)
            feats = self.backbone.forward_features(x)
            feats.retain_grad()
            logit = cab(self.backbone.forward_head(feats, pre_logits=True)).squeeze()
            obj = logit if clase == 1 else -logit
            self.backbone.zero_grad(set_to_none=True)
            obj.backward()
            w = feats.grad.mean(dim=(2, 3), keepdim=True)
            cam = torch.relu((w * feats).sum(1))[0].detach().float().cpu().numpy()
            cams.append(cam / (cam.max() + 1e-8))
        cam = np.mean(cams, 0)
        cam = cam / (cam.max() + 1e-8)
        cam = np.asarray(Image.fromarray(np.uint8(255 * cam)).resize((SIZE, SIZE), Image.BILINEAR)) / 255
        return cam


_MODELOS = {}


def modelos():
    """Los 4 modelos de mapa, con un unico backbone ResNet50 de ImageNet."""
    if not _MODELOS:
        bb = timm.create_model(BACKBONE, pretrained=True, num_classes=0).to(DEVICE).eval()
        for p in bb.parameters():
            p.requires_grad_(False)
        for m in MAPAS:
            _MODELOS[m] = ModeloMapa(bb, m)
    return _MODELOS


def evaluar(imgs224):
    """imgs224: dict mapa -> imagen de entrada. Devuelve probabilidades por mapa y la fusion."""
    md = modelos()
    p = {m: md[m].prob(imgs224[m]) for m in MAPAS}
    p["fusion"] = float(np.mean([p[m] for m in MAPAS]))
    return p
