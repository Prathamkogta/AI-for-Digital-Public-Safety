# """
# Streamlit demo app for the Denomination Classifier + Security Feature Guide.
# Run with: streamlit run app.py
# Requires denomination_best.pt + class_map.json in ../models/
# """

# import streamlit as st
# from PIL import Image

# st.set_page_config(page_title="Currency Identifier & Security Guide", page_icon="💵", layout="wide")

# @st.cache_resource
# def load_classifier():
#     try:
#         from inference import DenominationClassifier
#         return DenominationClassifier(), "trained"
#     except (FileNotFoundError, ImportError, ModuleNotFoundError):
#         return None, "fallback"

# # Rs 2000 notes withdrawn from circulation by RBI in May 2023 — excluded from model
# DENOM_COLORS = {
#     "10":         "#5C4033",
#     "20":         "#E65100",
#     "50":         "#1565C0",
#     "100":        "#2E7D32",
#     "200":        "#F9A825",
#     "500":        "#6A1B9A",
#     "Background": "#555555",
# }

# def render_result(result):
#     denom = result["denomination"]
#     conf  = result["confidence"]
#     color = DENOM_COLORS.get(denom, "#333")

#     if result["is_background"]:
#         st.warning("No currency note detected in this image. Try a clearer, well-lit photo of a single note.")
#         return

#     st.markdown(
#         f"""<div style="background:#F5F5F5;border-left:5px solid {color};border-radius:8px;
#                         padding:14px 18px;margin-bottom:12px;">
#               <div style="font-size:12px;color:#777;font-weight:500;">IDENTIFIED DENOMINATION</div>
#               <div style="font-size:28px;color:{color};font-weight:600;">Rs {denom}</div>
#               <div style="font-size:13px;color:#555;margin-top:2px;">Confidence: {conf*100:.1f}%</div>
#             </div>""",
#         unsafe_allow_html=True,
#     )

#     if conf < 0.70:
#         st.warning(
#             f"Confidence is low ({conf*100:.0f}%). The note may be damaged, partially obscured, "
#             "or not in the training set. Recommend manual verification."
#         )

# def main():
#     st.title("Currency Denomination Identifier & Security Feature Guide")
#     st.caption(
#         "Upload a photo of an Indian banknote to identify its denomination "
#         "and view the RBI security feature inspection guide for that note."
#     )

#     classifier, mode = load_classifier()
#     if mode == "fallback":
#         st.info(
#             "Trained model not loaded yet — denomination identification unavailable. "
#             "The security feature guide below will still work if you select a denomination manually.",
#             icon="ℹ️"
#         )

#     col_upload, col_result = st.columns([1, 1])

#     with col_upload:
#         uploaded = st.file_uploader("Upload note image", type=["jpg","jpeg","png"])
#         manual_denom = st.selectbox(
#             "Manual denomination (override or use if model not loaded)",
#             ["Auto-detect", "10", "20", "50", "100", "200", "500"],
#         )
#         if uploaded:
#             image = Image.open(uploaded)
#             st.image(image, caption="Uploaded image", use_container_width=True)

#     with col_result:
#         if uploaded:
#             result = None
#             if mode == "trained":
#                 with st.spinner("Identifying denomination..."):
#                     result = classifier.predict(image)
#                 render_result(result)
#                 denom_to_use = (
#                     result["denomination"]
#                     if manual_denom == "Auto-detect" and not result["is_background"]
#                     else manual_denom if manual_denom != "Auto-detect"
#                     else None
#                 )
#             else:
#                 denom_to_use = manual_denom if manual_denom != "Auto-detect" else None

#             if denom_to_use and denom_to_use != "Background":
#                 if result:
#                     with st.expander("All class probabilities"):
#                         for cls, p in sorted(result["all_probabilities"].items(), key=lambda x: -x[1]):
#                             st.progress(p, text=f"Rs {cls}: {p*100:.1f}%")

#     if uploaded and (
#         (result and not result["is_background"]) or
#         (manual_denom != "Auto-detect")
#     ):
#         denom_final = (
#             result["denomination"] if (result and not result["is_background"] and manual_denom == "Auto-detect")
#             else manual_denom
#         )
#         if denom_final and denom_final != "Auto-detect":
#             st.divider()
#             st.subheader(f"Security Feature Inspection Guide — Rs {denom_final}")
#             st.caption(
#                 "Boxes show where RBI-documented security features are located. "
#                 "Verify these zones on the physical note. "
#                 "UV-reactive zones require a UV lamp — not detectable from a normal photo."
#             )

#             if mode == "trained" and result and not result["is_background"]:
#                 annotated = classifier.get_annotated_image(image, denom_final)
#             else:
#                 from currency_layouts import visualize_regions
#                 annotated = visualize_regions(image.convert("RGB"), denom_final)

#             st.image(annotated, caption="Security feature zones overlay", use_container_width=True)

#             from currency_layouts import UV_REACTIVE_FEATURES
#             uv = UV_REACTIVE_FEATURES.get(str(denom_final), [])
#             if uv:
#                 st.info(f"UV-reactive zones for Rs {denom_final}: {', '.join(uv).replace('_',' ')}"
#                         " — check these with a UV lamp.")

#     with st.sidebar:
#         st.header("How to use this")
#         st.markdown("""
#         1. Upload a clear photo of a single Indian banknote
#         2. The model identifies the denomination (Rs 10, 20, 50, 100, 200, 500)
#         3. Rs 2000 notes are not included — RBI withdrew them from circulation in May 2023
#         4. The security feature overlay shows where RBI-documented
#            features are located on that specific denomination
#         4. Cross-check the physical note manually against the overlay

#         **Security features shown:**
#         - Security thread (red)
#         - Microprint zone (green)
#         - Serial number panels (blue)
#         - Identification mark (orange)
#         - Latent image zone (purple)

#         **UV features:** The yellow-highlighted zones are UV-reactive
#         per RBI documentation. A normal phone camera cannot detect UV
#         fluorescence — use a UV lamp to check these zones manually.
#         """)

# if __name__ == "__main__":
#     main()
# """
# Streamlit demo: Denomination Identification + Security Feature Analysis
# Run: streamlit run app.py
# """

# import numpy as np
# import streamlit as st
# from PIL import Image

# st.set_page_config(
#     page_title="Currency Security Analyser",
#     page_icon="💵",
#     layout="wide"
# )

# RISK_COLORS = {
#     "LIKELY GENUINE": ("#0F6E56", "#E1F5EE", "#1D9E75"),
#     "MODERATE RISK":  ("#854F0B", "#FAEEDA", "#BA7517"),
#     "HIGH RISK":      ("#A32D2D", "#FCEBEB", "#DC2626"),
# }

# FEATURE_DISPLAY = {
#     "security_thread":     "Security Thread",
#     "microprint_zone":     "Microprint Zone",
#     "serial_number":       "Serial Number",
#     "identification_mark": "Identification Mark",
#     "latent_image":        "Latent Image",
# }

# FEATURE_WEIGHTS_DISPLAY = {
#     "security_thread":     30,
#     "microprint_zone":     20,
#     "serial_number":       25,
#     "identification_mark": 15,
#     "latent_image":        10,
# }

# DENOM_COLORS = {
#     "10": "#5C4033", "20": "#E65100", "50": "#1565C0",
#     "100": "#2E7D32", "200": "#F9A825", "500": "#6A1B9A",
#     "Background": "#555555",
# }


# @st.cache_resource
# def load_analyser():
#     try:
#         from inference import CurrencyAnalyser
#         return CurrencyAnalyser(), "full"
#     except FileNotFoundError:
#         return None, "no_denom_model"
#     except (ImportError, ModuleNotFoundError):
#         return None, "no_torch"


# def render_denomination_card(denom_result: dict):
#     denom = denom_result["denomination"]
#     conf  = denom_result["confidence"]
#     color = DENOM_COLORS.get(denom, "#333")

#     if denom_result["is_background"]:
#         st.warning("No currency note detected. Try a clearer, well-lit photo.")
#         return

#     st.markdown(
#         f"""<div style="background:#F8F8F8;border-left:5px solid {color};
#                         border-radius:8px;padding:14px 18px;margin-bottom:12px;">
#               <div style="font-size:11px;color:#888;font-weight:500;
#                           text-transform:uppercase;letter-spacing:.05em;">
#                 Denomination Identified
#               </div>
#               <div style="font-size:32px;color:{color};font-weight:600;margin:4px 0;">
#                 ₹ {denom}
#               </div>
#               <div style="font-size:13px;color:#666;">
#                 Confidence: {conf*100:.1f}%
#               </div>
#             </div>""",
#         unsafe_allow_html=True,
#     )
#     if conf < 0.70:
#         st.warning(
#             f"Low denomination confidence ({conf*100:.0f}%). "
#             "Image may be blurry or partially obscured — try a clearer photo."
#         )


# def render_safety_score(security_result):
#     score = security_result.safety_score
#     level = security_result.risk_level
#     text_color, bg_color, bar_color = RISK_COLORS[level]

#     # Score gauge
#     st.markdown(
#         f"""<div style="background:{bg_color};border:1.5px solid {text_color};
#                         border-radius:12px;padding:16px 20px;margin-bottom:14px;">
#               <div style="font-size:11px;color:{text_color};font-weight:500;
#                           text-transform:uppercase;letter-spacing:.05em;">
#                 Safety Score
#               </div>
#               <div style="display:flex;align-items:baseline;gap:10px;margin:6px 0;">
#                 <span style="font-size:48px;font-weight:700;color:{text_color};">
#                   {score:.0f}
#                 </span>
#                 <span style="font-size:18px;color:{text_color};opacity:.7;">/ 100</span>
#               </div>
#               <div style="font-size:16px;font-weight:500;color:{text_color};">
#                 {level}
#               </div>
#             </div>""",
#         unsafe_allow_html=True,
#     )

#     # Score bar
#     st.markdown(
#         f"""<div style="background:#E0E0E0;border-radius:99px;height:10px;margin-bottom:16px;">
#               <div style="background:{bar_color};width:{score}%;height:100%;
#                           border-radius:99px;transition:width .3s;"></div>
#             </div>""",
#         unsafe_allow_html=True,
#     )

#     st.markdown(f"**Recommendation:** {security_result.recommendation}")


# def render_feature_breakdown(security_result):
#     st.subheader("Security Feature Analysis")
#     st.caption(
#         "Each feature's contribution to the safety score = "
#         "detection confidence × feature weight"
#     )

#     detected    = {d.class_name: d for d in security_result.detections}
#     missing     = set(security_result.missing_features)

#     for feature, display_name in FEATURE_DISPLAY.items():
#         weight = FEATURE_WEIGHTS_DISPLAY[feature]
#         col1, col2, col3 = st.columns([2, 3, 1])

#         with col1:
#             if feature in missing:
#                 st.markdown(f"🔴 **{display_name}**")
#                 st.caption(f"Weight: {weight}%  |  NOT DETECTED")
#             else:
#                 det  = detected[feature]
#                 conf = det.confidence
#                 if conf >= 0.70:
#                     icon = "🟢"
#                 elif conf >= 0.45:
#                     icon = "🟡"
#                 else:
#                     icon = "🔴"
#                 st.markdown(f"{icon} **{display_name}**")
#                 st.caption(f"Weight: {weight}%  |  Conf: {conf*100:.0f}%")

#         with col2:
#             score_component = security_result.per_feature_scores.get(feature, 0)
#             if feature in missing:
#                 st.progress(0.0, text="Not detected → 0 pts")
#             else:
#                 det = detected[feature]
#                 st.progress(
#                     float(det.confidence),
#                     text=f"Confidence: {det.confidence*100:.0f}%  →  {score_component:.1f} pts"
#                 )

#         with col3:
#             score_component = security_result.per_feature_scores.get(feature, 0)
#             st.metric("", f"{score_component:.1f} pts")

#     st.divider()
#     st.caption(
#         "**Score formula:** Σ (feature weight × detection confidence) × 100  |  "
#         "Missing feature = 0 confidence = full weight penalty  |  "
#         "Max score = 100 (all features detected at 100% confidence)"
#     )


# def render_formula_explainer():
#     with st.expander("How the safety score is calculated"):
#         st.markdown("""
#         | Feature | Weight | Reason |
#         |---|---|---|
#         | Security thread | 30% | Hardest to counterfeit — embedded in paper |
#         | Serial number | 25% | Font metrics + spacing pattern are highly distinctive |
#         | Microprint zone | 20% | Requires precision printing to replicate |
#         | Identification mark | 15% | Tactile + visual, visible in photos |
#         | Latent image | 10% | Angle-dependent, hardest to capture in flat photo |

#         **Formula:**
#         Safety Score = Σ (weight × YOLO confidence) × 100
#         If a feature is **not detected**, its contribution is **0** —
#         the full weight becomes a penalty. A perfect score of 100 means
#         all 5 features detected at 100% YOLO confidence.

#         **Thresholds:**
#         - ≥ 80 → Likely Genuine
#         - 60–79 → Moderate Risk (verify physically)
#         - < 60 → High Risk (do not accept)

#         **Important caveat:** Low score can also mean poor photo quality,
#         bad lighting, or partial note in frame — not necessarily counterfeit.
#         Always recommend physical verification for scores below 80.
#         """)


# def main():
#     st.title("💵 Currency Security Analyser")
#     st.caption(
#         "Step 1: Identify denomination · "
#         "Step 2: Detect security features with AI · "
#         "Step 3: Compute safety score"
#     )

#     analyser, mode = load_analyser()

#     if mode == "no_denom_model":
#         st.error(
#             "Denomination model not found. "
#             "Train it first using notebooks/train_denomination_classifier.ipynb."
#         )
#         return
#     if mode == "no_torch":
#         st.error("PyTorch not installed. Run: pip install torch torchvision")
#         return

#     yolo_ready = analyser.yolo_available
#     if not yolo_ready:
#         st.info(
#             "YOLO security detection model not trained yet — "
#             "denomination identification works, safety score unavailable. "
#             "Train it using notebooks/train_yolo_security_features.ipynb.",
#             icon="ℹ️"
#         )

#     col_upload, col_right = st.columns([1, 1])

#     with col_upload:
#         uploaded = st.file_uploader(
#             "Upload a note photo", type=["jpg", "jpeg", "png"]
#         )
#         manual_denom = st.selectbox(
#             "Manual denomination override (optional)",
#             ["Auto-detect", "10", "20", "50", "100", "200", "500"],
#         )
#         if uploaded:
#             image = Image.open(uploaded)
#             st.image(image, caption="Uploaded note", use_container_width=True)

#     if not uploaded:
#         with col_right:
#             st.markdown(
#                 """
#                 <div style="border:1.5px dashed #ccc;border-radius:12px;
#                             padding:40px;text-align:center;color:#aaa;margin-top:30px;">
#                   Upload a note photo to begin analysis
#                 </div>
#                 """,
#                 unsafe_allow_html=True,
#             )
#         return

#     with st.spinner("Analysing note..."):
#         analysis = analyser.analyse(image)

#     denom_result    = analysis["denomination_result"]
#     security_result = analysis["security_result"]

#     denom_to_use = (
#         denom_result["denomination"]
#         if manual_denom == "Auto-detect"
#         else manual_denom
#     )

#     with col_right:
#         render_denomination_card(denom_result)

#         if yolo_ready and security_result is not None:
#             st.divider()
#             render_safety_score(security_result)
#         elif not yolo_ready:
#             st.info("Train the YOLO model to see safety score here.")

#         with st.expander("All denomination probabilities"):
#             for cls, p in sorted(
#                 denom_result["all_probabilities"].items(), key=lambda x: -x[1]
#             ):
#                 st.progress(p, text=f"₹{cls}: {p*100:.1f}%")

#     # Security feature section
#     if yolo_ready and security_result is not None:
#         st.divider()

#         col_annotated, col_breakdown = st.columns([1, 1])

#         with col_annotated:
#             st.subheader("AI-Detected Security Features")
#             st.caption(
#                 "Bounding boxes are drawn by the trained YOLO model — "
#                 "not static overlays. Label shows feature name and detection confidence."
#             )
#             annotated_rgb = security_result.annotated_image[:, :, ::-1]
#             st.image(annotated_rgb, use_container_width=True)

#         with col_breakdown:
#             render_feature_breakdown(security_result)
#             render_formula_explainer()

#     elif not yolo_ready and not denom_result["is_background"]:
#         # Show static overlay as fallback
#         st.divider()
#         st.subheader("Security Feature Reference Overlay")
#         st.caption(
#             "Static RBI-documented feature zones shown as reference "
#             "(YOLO model not trained yet — boxes are not AI detections)."
#         )
#         from currency_layouts import visualize_regions
#         annotated_static = visualize_regions(
#             image.convert("RGB"), denom_to_use
#         )
#         col_a, col_b = st.columns([1, 1])
#         with col_a:
#             st.image(annotated_static, use_container_width=True)
#         with col_b:
#             from currency_layouts import UV_REACTIVE_FEATURES
#             uv = UV_REACTIVE_FEATURES.get(str(denom_to_use), [])
#             st.markdown("**Legend**")
#             st.markdown("🔴 Security thread &nbsp; 🟢 Microprint zone")
#             st.markdown("🔵 Serial number panels &nbsp; 🟠 Identification mark")
#             st.markdown("🟣 Latent image zone")
#             if uv:
#                 st.info(
#                     f"UV-reactive zones for ₹{denom_to_use}: "
#                     f"{', '.join(uv).replace('_', ' ')} — verify with UV lamp."
#                 )

#     with st.sidebar:
#         st.header("About this system")
#         st.markdown(f"""
#         **Stage 1 — Denomination**
#         EfficientNet-B0, 7-class classifier
#         (₹10, ₹20, ₹50, ₹100, ₹200, ₹500, Background)

#         **Stage 2 — Security features**
#         YOLOv8n trained to detect 5 security features
#         per denomination with per-feature confidence scores.
#         {'✅ YOLO model loaded' if yolo_ready else '⚠️ YOLO model not yet trained'}

#         **Safety score**
#         Weighted sum of YOLO confidences × feature importance.
#         ≥80 = Likely genuine · 60–79 = Moderate · <60 = High risk

#         **UV features**
#         Not detectable from normal photos — shown as reference zones
#         only. Use a UV lamp to verify UV-reactive security features.
#         """)


# if __name__ == "__main__":
#     main()

"""
Currency Security Analyser — Denomination ID + Front/Back Security Analysis
Run: streamlit run app.py
"""

import os
import sys
import traceback
import streamlit as st
from pathlib import Path
from PIL import Image

st.set_page_config(
    page_title="Currency Security Analyser",
    page_icon="💵",
    layout="wide"
)

# ── Suppress torch.classes Streamlit warning BEFORE any torch import ──────────
os.environ["TOKENIZERS_PARALLELISM"] = "false"
import warnings
warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", message=".*torch.classes.*")
warnings.filterwarnings("ignore", message=".*__path__._path.*")
warnings.filterwarnings("ignore", message=".*Tried to instantiate class.*")

# ── Path resolution ───────────────────────────────────────────────────────────
try:
    SRC_DIR    = Path(sys.argv[0]).resolve().parent
    MODELS_DIR = SRC_DIR.parent / "models"
except Exception:
    MODELS_DIR = Path(os.getcwd()).parent / "models"

DENOM_MODEL_PATH = MODELS_DIR / "denomination_best.pt"
CLASS_MAP_PATH   = MODELS_DIR / "class_map.json"
YOLO_MODEL_PATH  = MODELS_DIR / "security_yolo_best.pt"
SIDE_MODEL_PATH  = MODELS_DIR / "side_classifier.pt"

# ── Constants ─────────────────────────────────────────────────────────────────
DENOM_COLORS = {
    "10":  "#5C4033", "20":  "#E65100", "50":  "#1565C0",
    "100": "#2E7D32", "200": "#F9A825", "500": "#6A1B9A",
    "Background": "#555555",
}

RISK_STYLES = {
    "LIKELY GENUINE": ("#0F6E56", "#E1F5EE", "#1D9E75"),
    "MODERATE RISK":  ("#854F0B", "#FAEEDA", "#BA7517"),
    "HIGH RISK":      ("#A32D2D", "#FCEBEB", "#DC2626"),
}

FEATURE_DISPLAY = {
    "security_thread":      "Security Thread",
    "latent_image":         "Latent Image",
    "identification_mark":  "Identification Mark",
    "serial_number":        "Serial Number Panels",
    "microprint":           "Microprint Zone",
    "portrait_intaglio":    "Portrait (Intaglio)",
    "colour_shift_numeral": "Colour-Shift Numeral",
    "heritage_motif":       "Heritage Motif",
    "language_panel":       "Language Panel",
    "year_of_printing":     "Year of Printing",
    "swachh_bharat_logo":   "Swachh Bharat Logo",
}


# ── Denomination model loader — fully self-contained, no inference.py ─────────

@st.cache_resource(show_spinner=False)
def load_denomination_model():
    """
    Builds EfficientNet-B0 denomination classifier directly — avoids importing
    inference.py which triggers the torch.classes Streamlit warning chain.
    Returns (bundle_dict, status).
    status: True | 'no_model' | 'no_torch' | 'error:...'
    """
    if not DENOM_MODEL_PATH.exists() or not CLASS_MAP_PATH.exists():
        return None, "no_model"

    import warnings
    warnings.filterwarnings("ignore", category=UserWarning)
    warnings.filterwarnings("ignore", message=".*torch.classes.*")
    warnings.filterwarnings("ignore", message=".*Tried to instantiate class.*")

    try:
        import logging
        logging.getLogger("torch").setLevel(logging.ERROR)

        import json
        import torch
        import torch.nn as nn
        import torchvision.models as models
        import torchvision.transforms as T

        with open(CLASS_MAP_PATH) as f:
            cm = json.load(f)
        class_names = cm["class_names"]
        num_classes  = cm["num_classes"]

        backbone = models.efficientnet_b0(weights=None)
        backbone.classifier = nn.Sequential(
            nn.Dropout(p=0.3),
            nn.Linear(backbone.classifier[1].in_features, num_classes)
        )
        state = torch.load(
            DENOM_MODEL_PATH,
            map_location="cpu",
            weights_only=True,
        )
        backbone.load_state_dict(state)
        backbone.eval()

        transform = T.Compose([
            T.Resize((224, 224)),
            T.ToTensor(),
            T.Normalize(mean=[0.485, 0.456, 0.406],
                        std=[0.229, 0.224, 0.225]),
        ])

        return {
            "model":       backbone,
            "class_names": class_names,
            "num_classes": num_classes,
            "transform":   transform,
        }, True

    except FileNotFoundError:
        return None, "no_model"
    except (ImportError, ModuleNotFoundError) as e:
        print(f"[denom] Import error: {e}")
        return None, "no_torch"
    except Exception as e:
        print(f"[denom] Unexpected error: {e}")
        traceback.print_exc()
        return None, f"error: {e}"


def predict_denomination(bundle: dict, image: Image.Image) -> dict:
    """Run denomination prediction using the pre-loaded bundle."""
    import torch
    import torch.nn.functional as F

    tensor = bundle["transform"](image.convert("RGB")).unsqueeze(0)
    with torch.no_grad():
        probs = F.softmax(bundle["model"](tensor), dim=1)[0]

    idx   = int(torch.argmax(probs).item())
    names = bundle["class_names"]
    denom = names[idx]
    conf  = probs[idx].item()

    return {
        "denomination":      denom,
        "confidence":        conf,
        "is_background":     denom == "Background",
        "all_probabilities": {names[i]: probs[i].item() for i in range(len(names))},
    }


# ── Security analyser loader ──────────────────────────────────────────────────

@st.cache_resource(show_spinner=False)
def load_security_analyser():
    """
    Returns (analyser, status).
    conf_threshold=0.10 — lowered from 0.25 because model mAP is ~0.43,
    higher threshold causes all detections to be filtered out → zero scores.
    """
    if not YOLO_MODEL_PATH.exists() and not SIDE_MODEL_PATH.exists():
        return None, "not_trained"
    if not YOLO_MODEL_PATH.exists():
        return None, "no_yolo"
    if not SIDE_MODEL_PATH.exists():
        return None, "no_side_clf"

    try:
        import warnings
        warnings.filterwarnings("ignore", category=UserWarning)

        from security_scorer import SecurityAnalyser
        return SecurityAnalyser(
            yolo_path=YOLO_MODEL_PATH,
            side_model_path=SIDE_MODEL_PATH,
            conf_threshold=0.10,
        ), "ready"
    except Exception as e:
        print(f"[security] Error: {e}")
        traceback.print_exc()
        return None, f"error: {e}"


# ── UI components ─────────────────────────────────────────────────────────────

def render_denomination_card(result: dict):
    denom = result["denomination"]
    conf  = result["confidence"]
    color = DENOM_COLORS.get(denom, "#333")

    if result["is_background"]:
        st.warning(
            "No currency note detected. Try a clearer, well-lit photo.",
            icon="⚠️"
        )
        return

    st.markdown(
        f"""<div style="background:#F8F8F8;border-left:5px solid {color};
                        border-radius:8px;padding:14px 18px;margin-bottom:10px;">
              <div style="font-size:11px;color:#888;text-transform:uppercase;
                          letter-spacing:.05em;font-weight:500;">
                Denomination Identified
              </div>
              <div style="font-size:30px;color:{color};font-weight:600;margin:4px 0;">
                ₹ {denom}
              </div>
              <div style="font-size:12px;color:#666;">
                Confidence: {conf*100:.1f}%
              </div>
            </div>""",
        unsafe_allow_html=True,
    )
    if conf < 0.70:
        st.warning(
            f"Low confidence ({conf*100:.0f}%) — try a clearer photo "
            "or use the manual denomination override.",
            icon="⚠️"
        )


def render_combined_score(combined_result):
    score           = combined_result.combined_score
    level           = combined_result.risk_level
    text_c, bg_c, bar_c = RISK_STYLES[level]

    st.markdown(
        f"""<div style="background:{bg_c};border:1.5px solid {text_c};
                        border-radius:12px;padding:16px 20px;margin-bottom:12px;">
              <div style="font-size:11px;color:{text_c};font-weight:600;
                          text-transform:uppercase;letter-spacing:.05em;">
                Combined Safety Score
              </div>
              <div style="display:flex;align-items:baseline;gap:8px;margin:6px 0;">
                <span style="font-size:46px;font-weight:700;color:{text_c};">
                  {score:.0f}
                </span>
                <span style="font-size:16px;color:{text_c};opacity:.7;">/ 100</span>
              </div>
              <div style="font-size:15px;font-weight:500;color:{text_c};">{level}</div>
            </div>""",
        unsafe_allow_html=True,
    )
    st.markdown(
        f"""<div style="background:#E0E0E0;border-radius:99px;
                        height:10px;margin-bottom:12px;">
              <div style="background:{bar_c};width:{min(score, 100)}%;
                          height:100%;border-radius:99px;"></div>
            </div>""",
        unsafe_allow_html=True,
    )
    st.markdown(f"**{combined_result.recommendation}**")

    c1, c2, c3 = st.columns(3)
    c1.metric("Front score (65%)", f"{combined_result.front_result.score:.0f} / 100")
    c2.metric("Back score (35%)",  f"{combined_result.back_result.score:.0f} / 100")
    c3.metric("Combined",          f"{score:.0f} / 100")


def render_side_breakdown(side_result, label: str):
    st.markdown(f"**{label} — features detected**")
    st.caption(
        f"Side auto-detected with {side_result.side_confidence*100:.0f}% confidence"
    )

    if not side_result.per_feature_scores:
        st.warning("No feature scores available for this side.")
        return

    detected = {d.class_name: d for d in side_result.detections}
    missing  = set(side_result.missing_features)

    for feat, score_val in side_result.per_feature_scores.items():
        display = FEATURE_DISPLAY.get(feat, feat.replace("_", " ").title())
        c1, c2, c3 = st.columns([2, 3, 1])

        with c1:
            if feat in missing:
                st.markdown(f"🔴 **{display}**")
                st.caption("Not detected")
            else:
                det  = detected[feat]
                conf = det.confidence
                icon = "🟢" if conf >= 0.70 else "🟡" if conf >= 0.45 else "🔴"
                st.markdown(f"{icon} **{display}**")
                st.caption(f"Conf: {conf*100:.0f}%")

        with c2:
            if feat in missing:
                st.progress(0.0, text="Not detected → 0 pts")
            else:
                det = detected[feat]
                st.progress(
                    float(min(det.confidence, 1.0)),
                    text=f"{det.confidence*100:.0f}% → {score_val:.1f} pts"
                )

        with c3:
            st.metric("", f"{score_val:.1f}")


def render_formula_card():
    with st.expander("📐 How the combined score is calculated"):
        st.markdown("""
        **Per-side formula:**
        Side Score = Σ (feature_weight × YOLO_confidence) × 100
        Missing feature → confidence = 0 → full weight becomes penalty.

        **Front weights (65% of combined):**
        | Feature | Weight |
        |---|---|
        | Security thread | 30% |
        | Serial number | 20% |
        | Latent image | 15% |
        | Identification mark | 15% |
        | Microprint | 10% |
        | Portrait intaglio | 5% |
        | Colour-shift numeral | 5% |

        **Back weights (35% of combined):**
        | Feature | Weight |
        |---|---|
        | Heritage motif | 45% |
        | Language panel | 25% |
        | Year of printing | 15% |
        | Swachh Bharat logo | 15% |

        **Combined:**
        Combined Score = 0.65 × Front Score + 0.35 × Back Score
        ≥ 80 → Likely Genuine · 60–79 → Moderate Risk · < 60 → High Risk

        *Detection threshold: 0.10 (tuned for model mAP ~0.43)*
        """)


def render_static_overlay_fallback(image_a, image_b, denomination):
    from currency_layouts import visualize_regions
    st.info(
        "YOLO model not available — showing static RBI reference overlays.",
        icon="ℹ️"
    )
    col_f, col_b = st.columns(2)
    with col_f:
        st.caption("FRONT — reference feature zones")
        try:
            st.image(
                visualize_regions(image_a.convert("RGB"), denomination, side="front"),
                use_container_width=True
            )
        except Exception:
            st.image(image_a, use_container_width=True)
    with col_b:
        st.caption("BACK — reference feature zones")
        try:
            st.image(
                visualize_regions(image_b.convert("RGB"), denomination, side="back"),
                use_container_width=True
            )
        except Exception:
            st.image(image_b, use_container_width=True)


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    st.title("💵 Currency Security Analyser")
    st.caption(
        "Upload FRONT and BACK photos of a note → "
        "AI identifies denomination, detects security features on each side, "
        "and computes a combined safety score."
    )

    denom_bundle,      denom_status = load_denomination_model()
    security_analyser, sec_status   = load_security_analyser()
    denom_ready = (denom_status is True)

    # ── Sidebar ───────────────────────────────────────────────────────────────
    with st.sidebar:
        st.header("System Status")

        if denom_status is True:
            st.markdown("**Denomination model:** ✅ Ready")
        elif denom_status == "no_model":
            st.markdown("**Denomination model:** ⚠️ Files not found")
            st.caption("Need denomination_best.pt + class_map.json in models/")
        elif denom_status == "no_torch":
            st.markdown("**Denomination model:** ⚠️ Import error")
            st.caption("pip install torch torchvision")
        else:
            st.markdown(f"**Denomination model:** ⚠️ {str(denom_status)[:50]}")

        if sec_status == "ready":
            st.markdown("**Side classifier:** ✅ Ready")
            st.markdown("**YOLO security model:** ✅ Ready")
        elif sec_status == "not_trained":
            st.markdown("**Side classifier:** ⚠️ Not found")
            st.markdown("**YOLO security model:** ⚠️ Not found")
        elif sec_status == "no_yolo":
            st.markdown("**Side classifier:** ✅ Found")
            st.markdown("**YOLO security model:** ⚠️ Not found")
            st.caption(f"Expected: security_yolo_best.pt")
        elif sec_status == "no_side_clf":
            st.markdown("**Side classifier:** ⚠️ Not found")
            st.markdown("**YOLO security model:** ✅ Found")
        else:
            st.markdown(f"**Security models:** ⚠️ {str(sec_status)[:50]}")

        st.divider()
        st.markdown("**Model files:**")
        for name, path in [
            ("denomination_best.pt",  DENOM_MODEL_PATH),
            ("class_map.json",        CLASS_MAP_PATH),
            ("security_yolo_best.pt", YOLO_MODEL_PATH),
            ("side_classifier.pt",    SIDE_MODEL_PATH),
        ]:
            st.markdown(f"{'✅' if path.exists() else '❌'} `{name}`")

        st.divider()
        st.markdown("""
        **Score thresholds:**
        - 🟢 ≥ 80: Likely Genuine
        - 🟡 60–79: Moderate Risk
        - 🔴 < 60: High Risk

        **Side weights:**
        - Front: 65%
        - Back: 35%

        ₹2000 excluded — withdrawn by RBI May 2023.
        """)

    # ── Upload section ────────────────────────────────────────────────────────
    st.subheader("📷 Upload note photos")
    st.caption(
        "Upload both sides — system auto-detects front vs back. "
        "You don't need to label them."
    )

    col_a, col_b = st.columns(2)
    with col_a:
        upload_a = st.file_uploader(
            "Note photo 1", type=["jpg", "jpeg", "png"], key="img_a"
        )
        if upload_a:
            st.image(Image.open(upload_a), use_container_width=True)
    with col_b:
        upload_b = st.file_uploader(
            "Note photo 2", type=["jpg", "jpeg", "png"], key="img_b"
        )
        if upload_b:
            st.image(Image.open(upload_b), use_container_width=True)

    manual_denom = st.selectbox(
        "Manual denomination override (optional — use if model not loaded)",
        ["Auto-detect", "10", "20", "50", "100", "200", "500"],
    )

    if not upload_a or not upload_b:
        st.info(
            "Upload BOTH the front and back photo of the note to begin analysis.",
            icon="ℹ️"
        )
        return

    if not st.button("🔍 Analyse Note", type="primary", use_container_width=True):
        return

    image_a = Image.open(upload_a)
    image_b = Image.open(upload_b)

    # ── Stage 1: Denomination ─────────────────────────────────────────────────
    st.divider()
    st.subheader("Stage 1 — Denomination Identification")

    denomination = None
    denom_result = None

    if denom_ready:
        with st.spinner("Identifying denomination..."):
            try:
                denom_result = predict_denomination(denom_bundle, image_a)
                if not denom_result["is_background"]:
                    denomination = denom_result["denomination"]
            except Exception as e:
                st.error(f"Denomination prediction error: {e}")
                traceback.print_exc()

        if denom_result:
            render_denomination_card(denom_result)
            with st.expander("All denomination probabilities"):
                for cls, p in sorted(
                    denom_result["all_probabilities"].items(),
                    key=lambda x: -x[1]
                ):
                    st.progress(
                        float(min(p, 1.0)),
                        text=f"₹{cls}: {p*100:.1f}%"
                    )

    elif denom_status == "no_model":
        st.warning(
            "denomination_best.pt or class_map.json not found in models/. "
            "Train using train_denomination_classifier.ipynb on Colab.",
            icon="⚠️"
        )
    elif denom_status == "no_torch":
        st.warning(
            "PyTorch import issue — try restarting Streamlit: "
            "Ctrl+C then streamlit run app.py",
            icon="⚠️"
        )
    else:
        st.warning(f"Denomination model issue: {denom_status}", icon="⚠️")

    # Apply manual override
    if manual_denom != "Auto-detect":
        denomination = manual_denom
        if denom_result:
            st.caption(f"Manual override applied: using ₹{denomination}")

    if denomination is None:
        st.info(
            "Could not determine denomination automatically. "
            "Select one from the dropdown above to continue.",
            icon="ℹ️"
        )

    # ── Stage 2 + 3: Security analysis ───────────────────────────────────────
    st.divider()
    st.subheader("Stage 2 — Security Feature Analysis")

    if sec_status != "ready":
        if denomination:
            render_static_overlay_fallback(image_a, image_b, denomination)
        else:
            st.info(
                "Security analysis available once denomination is identified or "
                "manually selected.",
                icon="ℹ️"
            )
        return

    with st.spinner("Detecting security features on both sides..."):
        try:
            combined = security_analyser.analyse(image_a, image_b)
        except Exception as e:
            st.error(f"Security analysis error: {e}")
            traceback.print_exc()
            if denomination:
                render_static_overlay_fallback(image_a, image_b, denomination)
            return

    # ── Stage 3: Combined score ───────────────────────────────────────────────
    st.divider()
    st.subheader("Stage 3 — Combined Safety Score")
    render_combined_score(combined)
    render_formula_card()

    # ── Side-by-side detail ───────────────────────────────────────────────────
    st.divider()
    col_front, col_back = st.columns(2)

    with col_front:
        st.subheader("Front Side")
        front_r = combined.front_result
        try:
            st.image(
                front_r.annotated_image[:, :, ::-1],
                caption=f"Front — Score: {front_r.score:.0f}/100",
                use_container_width=True,
            )
        except Exception:
            st.image(image_a, use_container_width=True)
        render_side_breakdown(front_r, "Front")

    with col_back:
        st.subheader("Back Side")
        back_r = combined.back_result
        try:
            st.image(
                back_r.annotated_image[:, :, ::-1],
                caption=f"Back — Score: {back_r.score:.0f}/100",
                use_container_width=True,
            )
        except Exception:
            st.image(image_b, use_container_width=True)
        render_side_breakdown(back_r, "Back")

    # ── UV reference ──────────────────────────────────────────────────────────
    if denomination:
        try:
            from currency_layouts import UV_REACTIVE_FEATURES
            uv = UV_REACTIVE_FEATURES.get(str(denomination), [])
            if uv:
                st.info(
                    f"UV-reactive features for ₹{denomination}: "
                    f"{', '.join(uv).replace('_', ' ')} — "
                    "verify these with a UV lamp (not detectable from a normal photo).",
                    icon="🔆"
                )
        except Exception:
            pass


if __name__ == "__main__":
    main()