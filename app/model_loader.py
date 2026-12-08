from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image
from torchvision import models

CKPT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "models" / "student_kd_best.pt"
IMG_SIZE = 224
MEAN = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")


class Net(nn.Module):
    """Sama persis dengan Net di kd_common.py."""

    def __init__(self, backbone, feature_dim, num_classes):
        super().__init__()
        self.backbone = backbone
        self.fc1 = nn.Linear(feature_dim, 256)
        self.dropout = nn.Dropout(0.5)
        self.out = nn.Linear(256, num_classes)

    def forward(self, x):
        h = F.relu(self.fc1(self.backbone(x)))
        return self.out(self.dropout(h))


def load_model():
    ckpt = torch.load(CKPT_PATH, map_location=device, weights_only=False)
    classes = ckpt["classes"]

    backbone = models.mobilenet_v2(weights=None)  # bobot diisi dari checkpoint
    feature_dim = backbone.classifier[1].in_features
    backbone.classifier = nn.Identity()

    model = Net(backbone, feature_dim, len(classes))
    model.load_state_dict(ckpt["model"])
    return model.to(device).eval(), classes


def preprocess(img):
    img = img.convert("RGB").resize((IMG_SIZE, IMG_SIZE), Image.BILINEAR)
    x = torch.from_numpy(np.asarray(img, dtype=np.uint8).copy())
    x = x.permute(2, 0, 1).float().div(255.0)
    mean = torch.tensor(MEAN).view(3, 1, 1)
    std = torch.tensor(STD).view(3, 1, 1)
    return ((x - mean) / std).unsqueeze(0)