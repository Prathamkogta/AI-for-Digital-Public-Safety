"""
Local CPU inference: denomination classification + YOLO security detection.
Denomination model: EfficientNet-B0 (denomination_best.pt + class_map.json)
Security model:     YOLOv8n (security_yolo_best.pt)
"""

import json
from pathlib import Path

import torch
import torch.nn.functional as F
import torchvision.models as models
import torchvision.transforms as T
from PIL import Image

from currency_layouts import get_all_regions, visualize_regions, UV_REACTIVE_FEATURES
from security_scorer import SecurityFeatureDetector, get_static_fallback, YOLO_PATH

MODELS_DIR     = Path(__file__).resolve().parent.parent / "models"
MODEL_PATH     = MODELS_DIR / "denomination_best.pt"
CLASS_MAP_PATH = MODELS_DIR / "class_map.json"
EXCLUDED_DENOMINATIONS = {"2000"}

_EVAL_TRANSFORM = T.Compose([
    T.Resize((224, 224)),
    T.ToTensor(),
    T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])


class DenominationClassifier:
    """Unchanged from previous version — EfficientNet-B0 denomination classifier."""

    def __init__(self, model_path=MODEL_PATH, class_map_path=CLASS_MAP_PATH, device="cpu"):
        if not model_path.exists() or not class_map_path.exists():
            raise FileNotFoundError(
                f"Denomination model not found at {MODELS_DIR}.\n"
                "Run notebooks/train_denomination_classifier.ipynb on Colab first."
            )
        with open(class_map_path) as f:
            cm = json.load(f)
        self.class_names = cm["class_names"]
        self.num_classes  = cm["num_classes"]
        self.device = torch.device(device)

        import torch.nn as nn
        backbone = models.efficientnet_b0(weights=None)
        backbone.classifier = nn.Sequential(
            nn.Dropout(p=0.3),
            nn.Linear(backbone.classifier[1].in_features, self.num_classes)
        )
        backbone.load_state_dict(torch.load(model_path, map_location=self.device))
        backbone.eval()
        self.model = backbone.to(self.device)

    @torch.no_grad()
    def predict(self, image: Image.Image) -> dict:
        tensor = _EVAL_TRANSFORM(image.convert("RGB")).unsqueeze(0).to(self.device)
        logits = self.model(tensor)
        probs  = F.softmax(logits, dim=1)[0]
        idx    = int(torch.argmax(probs).item())
        denom  = self.class_names[idx]
        conf   = probs[idx].item()
        all_probs = {self.class_names[i]: probs[i].item() for i in range(self.num_classes)}
        return {
            "denomination": denom,
            "confidence":   conf,
            "is_background": denom == "Background",
            "all_probabilities": all_probs,
        }

    def get_annotated_image(self, image: Image.Image, denomination: str) -> Image.Image:
        if denomination == "Background":
            return image.convert("RGB")
        return visualize_regions(image.convert("RGB"), denomination)


class CurrencyAnalyser:
    """
    Combined analyser: runs denomination classification then YOLO security detection.
    Use this in the Streamlit app — single entry point for both stages.
    """

    def __init__(self):
        self.denom_model = DenominationClassifier()

        # Try to load YOLO security model — gracefully degrade if not trained yet
        if YOLO_PATH.exists():
            self.security_detector = SecurityFeatureDetector()
            self.yolo_available = True
        else:
            self.security_detector = None
            self.yolo_available = False
            print(
                "YOLO security model not found — running without security detection.\n"
                "Train it using notebooks/train_yolo_security_features.ipynb."
            )

    def analyse(self, image: Image.Image) -> dict:
        """
        Full pipeline: denomination → security features → safety score.

        Returns dict with:
            denomination_result : output of DenominationClassifier.predict()
            security_result     : SecurityResult dataclass (or None if YOLO not trained)
            yolo_available      : bool
        """
        denom_result = self.denom_model.predict(image)
        security_result = None

        if self.yolo_available and not denom_result["is_background"]:
            security_result = self.security_detector.detect(image)

        return {
            "denomination_result": denom_result,
            "security_result":     security_result,
            "yolo_available":      self.yolo_available,
        }