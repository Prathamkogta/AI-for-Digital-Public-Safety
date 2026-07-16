# """
# Local CPU inference for the fine-tuned MuRIL scam classifier.

# MuRIL-base is ~240M parameters -- inference on CPU is a bit heavier than
# the currency CNN but still fast enough for an interactive demo (well
# under a second per message on a modern laptop CPU).
# """

# import json
# from pathlib import Path

# import torch
# import torch.nn.functional as F
# from transformers import AutoTokenizer, AutoModelForSequenceClassification

# from scam_corpus import FRAUD_CATEGORIES

# MODEL_DIR = Path(__file__).resolve().parent.parent / "models" / "scam_classifier_final"


# class ScamClassifier:
#     def __init__(self, model_dir: Path = MODEL_DIR, device: str = "cpu"):
#         if not model_dir.exists():
#             raise FileNotFoundError(
#                 f"No trained model found at {model_dir}.\n"
#                 "Train it first using notebooks/train_scam_classifier.ipynb on Colab, "
#                 "then download the scam_classifier_final/ folder to this path."
#             )

#         self.device = torch.device(device)
#         self.tokenizer = AutoTokenizer.from_pretrained(model_dir)
#         self.model = AutoModelForSequenceClassification.from_pretrained(model_dir).to(self.device)
#         self.model.eval()

#         with open(model_dir / "category_map.json") as f:
#             cat_map = json.load(f)
#         self.id2cat = {int(k): v for k, v in cat_map["id2cat"].items()}

#     @torch.no_grad()
#     def classify(self, text: str) -> dict:
#         """
#         Returns:
#             category: predicted fraud category (or 'legitimate')
#             confidence: float 0-1
#             is_suspicious: bool (False only if category == 'legitimate')
#             red_flags: list of explanation strings for this category
#             all_probabilities: {category: prob} for every class
#         """
#         inputs = self.tokenizer(text, truncation=True, padding=True, max_length=128, return_tensors="pt").to(self.device)
#         logits = self.model(**inputs).logits
#         probs = F.softmax(logits, dim=1)[0]

#         pred_id = int(torch.argmax(probs).item())
#         category = self.id2cat[pred_id]
#         confidence = probs[pred_id].item()

#         all_probs = {self.id2cat[i]: probs[i].item() for i in range(len(self.id2cat))}

#         return {
#             "category": category,
#             "confidence": confidence,
#             "is_suspicious": category != "legitimate",
#             "red_flags": FRAUD_CATEGORIES.get(category, {}).get("red_flags", []),
#             "all_probabilities": all_probs,
#         }


# if __name__ == "__main__":
#     import sys

#     classifier = ScamClassifier()

#     test_messages = [
#         "This is Inspector Sharma from CBI. Your parcel was seized. Stay on this video call and transfer Rs 50000 immediately.",
#         "Your order has been shipped and will arrive tomorrow. Track it on our official app.",
#         "Congratulations! You won an iPhone. Share the OTP sent to your number to claim it.",
#     ] if len(sys.argv) < 2 else [sys.argv[1]]

#     for msg in test_messages:
#         result = classifier.classify(msg)
#         print(f"\nMessage: {msg}")
#         print(f"  -> {result['category'].upper()} (confidence: {result['confidence']*100:.1f}%)")
#         if result["is_suspicious"]:
#             print(f"  Red flags: {result['red_flags']}")

"""
Local CPU inference for the fine-tuned MuRIL scam classifier.
Now returns red_flags AND what_to_do per category (both dynamic from scam_corpus).
"""

import json
from pathlib import Path

import torch
import torch.nn.functional as F
from transformers import AutoTokenizer, AutoModelForSequenceClassification

from scam_corpus import get_category_info

MODEL_DIR = Path(__file__).resolve().parent.parent / "models" / "scam_classifier_final"


class ScamClassifier:
    def __init__(self, model_dir: Path = MODEL_DIR, device: str = "cpu"):
        if not model_dir.exists():
            raise FileNotFoundError(
                f"No trained model found at {model_dir}.\n"
                "Train it first using notebooks/train_scam_classifier.ipynb on Colab, "
                "then download the scam_classifier_final/ folder to this path."
            )
        self.device    = torch.device(device)
        self.tokenizer = AutoTokenizer.from_pretrained(model_dir)
        self.model     = AutoModelForSequenceClassification.from_pretrained(model_dir).to(self.device)
        self.model.eval()

        with open(model_dir / "category_map.json") as f:
            cat_map = json.load(f)
        self.id2cat = {int(k): v for k, v in cat_map["id2cat"].items()}

    @torch.no_grad()
    def classify(self, text: str) -> dict:
        inputs = self.tokenizer(
            text, truncation=True, padding=True,
            max_length=128, return_tensors="pt"
        ).to(self.device)
        logits = self.model(**inputs).logits
        probs  = F.softmax(logits, dim=1)[0]

        pred_id    = int(torch.argmax(probs).item())
        category   = self.id2cat[pred_id]
        confidence = probs[pred_id].item()

        # All class probabilities — includes 'legitimate'
        all_probs = {self.id2cat[i]: probs[i].item() for i in range(len(self.id2cat))}

        # Dynamic red flags + actions from scam_corpus
        cat_info = get_category_info(category)

        return {
            "category":        category,
            "confidence":      confidence,
            "is_suspicious":   category != "legitimate",
            "red_flags":       cat_info["red_flags"],
            "what_to_do":      cat_info["what_to_do"],
            "all_probabilities": all_probs,
        }