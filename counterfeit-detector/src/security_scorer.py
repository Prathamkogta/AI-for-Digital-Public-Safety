# """
# Security feature detection + safety score computation using trained YOLOv8 model.

# SAFETY SCORE FORMULA:
#     score = Σ (feature_weight × best_detection_confidence) × 100

# Feature weights (sum to 1.0) based on RBI security hierarchy:
#     security_thread:     0.30  — hardest to counterfeit, most distinctive
#     serial_number:       0.25  — font metrics + spacing are highly distinctive
#     microprint_zone:     0.20  — requires precision printing to replicate
#     identification_mark: 0.15  — tactile + visual, visible in photos
#     latent_image:        0.10  — angle-dependent, hardest to capture

# If a feature is NOT detected → its contribution = 0 (penalises absence fully)
# If a feature IS detected → contribution = weight × confidence

# Thresholds:
#     ≥ 80 → LIKELY GENUINE   (green)
#     60-79 → MODERATE RISK   (amber)
#     < 60  → HIGH RISK       (red)

# NOTE: This is a SCREENING TOOL, not a forensic verifier.
# Low confidence may mean the note is fake OR the photo quality is poor.
# Always recommend physical verification for borderline scores.
# """

# from pathlib import Path
# from dataclasses import dataclass

# import torch
# import numpy as np
# from PIL import Image

# # Feature weights — these are the importance values in the safety score formula
# FEATURE_WEIGHTS = {
#     "security_thread":     0.30,
#     "microprint_zone":     0.20,
#     "serial_number":       0.25,
#     "identification_mark": 0.15,
#     "latent_image":        0.10,
# }

# CLASSES = list(FEATURE_WEIGHTS.keys())
# CLASS_TO_ID = {c: i for i, c in enumerate(CLASSES)}
# ID_TO_CLASS = {i: c for i, c in enumerate(CLASSES)}

# MODELS_DIR  = Path(__file__).resolve().parent.parent / "models"
# YOLO_PATH   = MODELS_DIR / "security_yolo_best.pt"

# # Score thresholds
# THRESHOLD_GENUINE  = 80.0
# THRESHOLD_MODERATE = 60.0


# @dataclass
# class FeatureDetection:
#     class_name:  str
#     confidence:  float        # 0-1 YOLO confidence
#     box_xyxy:    list         # [x1, y1, x2, y2] in pixel coords
#     weight:      float        # feature importance weight
#     contribution: float       # weight × confidence, score component


# @dataclass
# class SecurityResult:
#     safety_score:    float               # 0-100
#     risk_level:      str                 # LIKELY GENUINE / MODERATE RISK / HIGH RISK
#     risk_color:      str                 # green / amber / red
#     detections:      list                # list of FeatureDetection
#     missing_features: list               # feature names not detected
#     annotated_image: np.ndarray          # BGR numpy array with boxes drawn
#     per_feature_scores: dict             # {feature_name: contribution*100}
#     recommendation:  str


# class SecurityFeatureDetector:
#     def __init__(self, model_path: Path = YOLO_PATH, conf_threshold: float = 0.25):
#         """
#         Args:
#             model_path:     path to trained security_yolo_best.pt
#             conf_threshold: minimum YOLO confidence to count a detection (0.25 = 25%)
#         """
#         if not model_path.exists():
#             raise FileNotFoundError(
#                 f"YOLO model not found at {model_path}.\n"
#                 "Train it first using notebooks/train_yolo_security_features.ipynb "
#                 "then download security_yolo_best.pt to models/."
#             )

#         from ultralytics import YOLO
#         self.model = YOLO(str(model_path))
#         self.conf_threshold = conf_threshold

#     def detect(self, image: Image.Image) -> SecurityResult:
#         """
#         Runs YOLO detection on a note image and returns a SecurityResult
#         with per-feature confidences and a 0-100 safety score.

#         Args:
#             image: PIL Image of the currency note (any size — resized internally)

#         Returns:
#             SecurityResult dataclass
#         """
#         img_rgb = image.convert("RGB")
#         results  = self.model(img_rgb, conf=self.conf_threshold, verbose=False)
#         result   = results[0]

#         # Parse detections
#         detections = []
#         detected_classes = set()

#         if result.boxes is not None and len(result.boxes):
#             boxes  = result.boxes.xyxy.cpu().numpy()    # [N, 4] x1y1x2y2
#             confs  = result.boxes.conf.cpu().numpy()    # [N]
#             class_ids = result.boxes.cls.cpu().numpy().astype(int)  # [N]

#             # For each class, keep only the highest-confidence detection
#             best_per_class = {}
#             for box, conf, cls_id in zip(boxes, confs, class_ids):
#                 cls_name = ID_TO_CLASS.get(cls_id)
#                 if cls_name is None:
#                     continue
#                 if cls_name not in best_per_class or conf > best_per_class[cls_name][1]:
#                     best_per_class[cls_name] = (box, conf)

#             for cls_name, (box, conf) in best_per_class.items():
#                 weight = FEATURE_WEIGHTS.get(cls_name, 0.0)
#                 detections.append(FeatureDetection(
#                     class_name=cls_name,
#                     confidence=float(conf),
#                     box_xyxy=box.tolist(),
#                     weight=weight,
#                     contribution=weight * float(conf),
#                 ))
#                 detected_classes.add(cls_name)

#         # Features not detected at all → contribution = 0
#         missing = [f for f in FEATURE_WEIGHTS if f not in detected_classes]

#         # Safety score
#         total_contribution = sum(d.contribution for d in detections)
#         safety_score = round(total_contribution * 100, 1)

#         # Risk level
#         if safety_score >= THRESHOLD_GENUINE:
#             risk_level = "LIKELY GENUINE"
#             risk_color = "green"
#         elif safety_score >= THRESHOLD_MODERATE:
#             risk_level = "MODERATE RISK"
#             risk_color = "amber"
#         else:
#             risk_level = "HIGH RISK"
#             risk_color = "red"

#         # Per-feature score breakdown (for display)
#         per_feature = {}
#         for d in detections:
#             per_feature[d.class_name] = round(d.contribution * 100, 1)
#         for m in missing:
#             per_feature[m] = 0.0

#         # Recommendation text
#         if risk_level == "LIKELY GENUINE":
#             rec = ("All key security features detected with high confidence. "
#                    "Note appears consistent with a genuine RBI-issued banknote.")
#         elif risk_level == "MODERATE RISK":
#             missing_str = ", ".join(m.replace("_", " ") for m in missing) or "none"
#             rec = (f"Some security features detected with low confidence or absent "
#                    f"(missing: {missing_str}). Recommend physical verification — "
#                    f"check security thread under light and microprint with magnifier.")
#         else:
#             missing_str = ", ".join(m.replace("_", " ") for m in missing) or "none"
#             rec = (f"Multiple security features not detected (missing: {missing_str}). "
#                    f"High likelihood of counterfeit or very poor image quality. "
#                    f"Do NOT accept this note. Submit for verification to nearest bank branch.")

#         # Annotated image
#         annotated = result.plot(
#             conf=True,
#             line_width=2,
#             font_size=14,
#             labels=True,
#         )

#         return SecurityResult(
#             safety_score=safety_score,
#             risk_level=risk_level,
#             risk_color=risk_color,
#             detections=detections,
#             missing_features=missing,
#             annotated_image=annotated,
#             per_feature_scores=per_feature,
#             recommendation=rec,
#         )


# def get_static_fallback(denomination: str) -> dict:
#     """
#     Returns a static feature layout when the YOLO model isn't trained yet.
#     Used by the Streamlit app as a fallback so the UI works before training.
#     Returns per_feature_scores all as None (not zero) to distinguish
#     'model not trained' from 'feature genuinely not detected'.
#     """
#     from currency_layouts import DENOM_LAYOUTS
#     layout = DENOM_LAYOUTS.get(str(denomination), {})
#     return {
#         region: None   # None = untrained, 0 = detected with 0 conf
#         for region in FEATURE_WEIGHTS
#     }

"""
Security feature detection and combined safety score for front + back note images.

Pipeline:
  1. Side classifier auto-detects which image is front, which is back
  2. YOLO runs on front image → detects front security features
  3. YOLO runs on back image  → detects back features
  4. Combined score: 0.65 × front_score + 0.35 × back_score

Score formula per side:
    side_score = Σ (feature_weight × best_detection_confidence) × 100
    Missing features contribute 0 (penalises absence)

Thresholds (combined score):
    ≥ 80 → LIKELY GENUINE
    60–79 → MODERATE RISK
    < 60  → HIGH RISK
"""

from dataclasses import dataclass, field
from pathlib import Path

import torch
import numpy as np
from PIL import Image

from currency_layouts import (
    FRONT_WEIGHTS, BACK_WEIGHTS,
    FRONT_COMBINED_WEIGHT, BACK_COMBINED_WEIGHT,
    FRONT_FEATURES, BACK_FEATURES, ALL_CLASSES,
    CLASS_TO_ID, ID_TO_CLASS,
    UV_REACTIVE_FEATURES,
)
from side_classifier import SideClassifier, SIDE_MODEL_PATH

MODELS_DIR    = Path(__file__).resolve().parent.parent / "models"
YOLO_V2_PATH  = MODELS_DIR / "security_yolo_best.pt"

THRESHOLD_GENUINE  = 80.0
THRESHOLD_MODERATE = 60.0


@dataclass
class FeatureDetection:
    class_name:   str
    confidence:   float
    box_xyxy:     list
    weight:       float
    contribution: float   # weight × confidence


@dataclass
class SideResult:
    side:              str                  # "front" or "back"
    side_confidence:   float               # side classifier confidence
    score:             float               # 0-100 side safety score
    detections:        list = field(default_factory=list)
    missing_features:  list = field(default_factory=list)
    per_feature_scores:dict = field(default_factory=dict)
    annotated_image:   object = None       # BGR numpy array from YOLO


@dataclass
class CombinedSecurityResult:
    front_result:   SideResult
    back_result:    SideResult
    combined_score: float
    risk_level:     str
    risk_color:     str
    recommendation: str


class SecurityAnalyser:
    """
    Main entry point. Takes two PIL Images (user uploads front+back),
    auto-detects which is which, runs YOLO on each, returns CombinedSecurityResult.
    """

    def __init__(
        self,
        yolo_path:      Path = YOLO_V2_PATH,
        side_model_path:Path = SIDE_MODEL_PATH,
        conf_threshold: float = 0.25,
        device:         str = "cpu",
    ):
        self.device = device
        self.conf   = conf_threshold

        # Load YOLO
        if not yolo_path.exists():
            raise FileNotFoundError(
                f"YOLO v2 model not found at {yolo_path}.\n"
                "Train using notebooks/train_yolo_v2.ipynb"
            )
        from ultralytics import YOLO
        self.yolo = YOLO(str(yolo_path))

        # Load side classifier
        if not side_model_path.exists():
            raise FileNotFoundError(
                f"Side classifier not found at {side_model_path}.\n"
                "Train using notebooks/train_side_classifier.ipynb"
            )
        self.side_clf = SideClassifier(side_model_path, device=device)

    def _detect_features(self, image: Image.Image, expected_side: str) -> SideResult:
        """Run YOLO on one image and compute side safety score."""
        img_rgb = image.convert("RGB")
        results = self.yolo(img_rgb, conf=self.conf, verbose=False)
        result  = results[0]

        # Which features and weights apply to this side
        expected_features = FRONT_FEATURES if expected_side == "front" else BACK_FEATURES
        weights           = FRONT_WEIGHTS  if expected_side == "front" else BACK_WEIGHTS

        # Parse detections — keep best confidence per class
        best_per_class = {}
        if result.boxes is not None and len(result.boxes):
            boxes     = result.boxes.xyxy.cpu().numpy()
            confs     = result.boxes.conf.cpu().numpy()
            class_ids = result.boxes.cls.cpu().numpy().astype(int)

            for box, conf, cls_id in zip(boxes, confs, class_ids):
                cls_name = ID_TO_CLASS.get(cls_id)
                if cls_name not in expected_features:
                    continue   # ignore features from the wrong side
                if cls_name not in best_per_class or conf > best_per_class[cls_name][1]:
                    best_per_class[cls_name] = (box, float(conf))

        # Build detection objects
        detections      = []
        detected_names  = set()
        per_feature     = {}

        for cls_name, (box, conf) in best_per_class.items():
            w = weights.get(cls_name, 0.0)
            detections.append(FeatureDetection(
                class_name=cls_name, confidence=conf,
                box_xyxy=box.tolist(), weight=w,
                contribution=w * conf,
            ))
            detected_names.add(cls_name)
            per_feature[cls_name] = round(w * conf * 100, 1)

        missing = [f for f in expected_features if f not in detected_names]
        for m in missing:
            per_feature[m] = 0.0

        score = round(sum(d.contribution for d in detections) * 100, 1)

        # Annotated image
        annotated = result.plot(conf=True, line_width=2, font_size=12, labels=True)

        return SideResult(
            side=expected_side,
            side_confidence=0.0,   # filled in by analyse()
            score=score,
            detections=detections,
            missing_features=missing,
            per_feature_scores=per_feature,
            annotated_image=annotated,
        )

    def analyse(self, image_a: Image.Image, image_b: Image.Image) -> CombinedSecurityResult:
        """
        Takes two images (any order — front/back auto-detected).
        Returns CombinedSecurityResult with both side analyses and combined score.
        """
        # Detect which image is front, which is back
        pred_a = self.side_clf.predict(image_a)
        pred_b = self.side_clf.predict(image_b)

        if pred_a["side"] == "front":
            front_img, back_img       = image_b, image_a
            front_conf, back_conf     = pred_a["confidence"], pred_b["confidence"]
        else:
            front_img, back_img       = image_a, image_b
            front_conf, back_conf     = pred_b["confidence"], pred_a["confidence"]

        front_result = self._detect_features(front_img, "front")
        back_result  = self._detect_features(back_img,  "back")

        front_result.side_confidence = front_conf
        back_result.side_confidence  = back_conf

        # Combined score
        combined = round(
            FRONT_COMBINED_WEIGHT * front_result.score +
            BACK_COMBINED_WEIGHT  * back_result.score,
            1
        )

        if combined >= THRESHOLD_GENUINE:
            risk_level = "LIKELY GENUINE"
            risk_color = "green"
            rec        = ("Security features detected on both sides with high confidence. "
                          "Note appears consistent with a genuine RBI-issued banknote.")
        elif combined >= THRESHOLD_MODERATE:
            all_missing = (
                [f"Front: {m}" for m in front_result.missing_features] +
                [f"Back: {m}"  for m in back_result.missing_features]
            )
            missing_str = ", ".join(all_missing[:4]) or "none"
            risk_level  = "MODERATE RISK"
            risk_color  = "amber"
            rec         = (f"Some features detected with low confidence or absent "
                           f"({missing_str}). Recommend physical verification — "
                           f"check security thread under light and with UV lamp.")
        else:
            all_missing = (
                [f"Front: {m}" for m in front_result.missing_features] +
                [f"Back: {m}"  for m in back_result.missing_features]
            )
            missing_str = ", ".join(all_missing[:4]) or "none"
            risk_level  = "HIGH RISK"
            risk_color  = "red"
            rec         = (f"Multiple security features not detected ({missing_str}). "
                           f"Do NOT accept this note. Submit to nearest bank branch for verification.")

        return CombinedSecurityResult(
            front_result=front_result,
            back_result=back_result,
            combined_score=combined,
            risk_level=risk_level,
            risk_color=risk_color,
            recommendation=rec,
        )


def get_static_fallback_front(denomination: str) -> dict:
    return {f: None for f in FRONT_FEATURES}


def get_static_fallback_back(denomination: str) -> dict:
    return {f: None for f in BACK_FEATURES}