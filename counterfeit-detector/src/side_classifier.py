"""
Lightweight front/back side classifier for currency notes.

Trained on the same dataset images — front images have the Gandhi portrait
on the right side, back images have the heritage motif center-dominant.
EfficientNet-B0 feature extractor → 2-class head (front/back).

Why we need this:
  - User uploads both images but we need to know which is which
  - Auto-detection means user doesn't need to manually label "this is front"
  - Even if they upload in wrong order, the system self-corrects
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision.models as models
import torchvision.transforms as T
from pathlib import Path
from PIL import Image

MODELS_DIR      = Path(__file__).resolve().parent.parent / "models"
SIDE_MODEL_PATH = MODELS_DIR / "side_classifier.pt"

SIDES    = ["front", "back"]
SIDE2ID  = {"front": 0, "back": 1}
ID2SIDE  = {0: "front", 1: "back"}

_EVAL_TRANSFORM = T.Compose([
    T.Resize((224, 224)),
    T.ToTensor(),
    T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])


def build_side_model(pretrained: bool = True) -> nn.Module:
    backbone = models.efficientnet_b0(
        weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1 if pretrained else None
    )
    in_features = backbone.classifier[1].in_features
    backbone.classifier = nn.Sequential(
        nn.Dropout(p=0.3),
        nn.Linear(in_features, 2)  # front / back
    )
    return backbone


class SideClassifier:
    def __init__(self, model_path: Path = SIDE_MODEL_PATH, device: str = "cpu"):
        if not model_path.exists():
            raise FileNotFoundError(
                f"Side classifier not found at {model_path}.\n"
                "Train it using notebooks/train_side_classifier.ipynb"
            )
        self.device = torch.device(device)
        self.model  = build_side_model(pretrained=False).to(self.device)
        self.model.load_state_dict(torch.load(model_path, map_location=self.device))
        self.model.eval()

    @torch.no_grad()
    def predict(self, image: Image.Image) -> dict:
        tensor = _EVAL_TRANSFORM(image.convert("RGB")).unsqueeze(0).to(self.device)
        logits = self.model(tensor)
        probs  = F.softmax(logits, dim=1)[0]
        idx    = int(torch.argmax(probs).item())
        return {
            "side":       ID2SIDE[idx],
            "confidence": float(probs[idx]),
            "is_front":   idx == 0,
        }


if __name__ == "__main__":
    m = build_side_model(pretrained=False)
    dummy = torch.randn(2, 3, 224, 224)
    out   = m(dummy)
    print("Side model output shape:", out.shape)  # [2, 2]
    print("Classes:", SIDES)