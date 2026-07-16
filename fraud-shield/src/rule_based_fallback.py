# """
# Lightweight rule-based fallback classifier.

# Use case: your friend/teammate can build and test the Streamlit UI and
# the geospatial integration TODAY, before the MuRIL fine-tuning finishes
# on Colab. This uses simple keyword/pattern matching per category --
# clearly worse than the trained model, but enough to validate UX flow,
# demo timing, and the integration points. Swap to ScamClassifier
# (inference.py) once training is done; the app.py already does this
# automatically (tries the real model first, falls back to this).

# Do not present this as your final model in the demo -- it's scaffolding.
# """

# import re

# from scam_corpus import FRAUD_CATEGORIES

# _KEYWORD_RULES = {
#     "digital_arrest": [
#         r"\bcbi\b", r"\benforcement directorate\b", r"\bed\b", r"\bcustoms\b",
#         r"\bdigital arrest\b", r"\bvideo call\b.*\b(stay|do not disconnect)\b",
#         r"\bparcel.*seized\b", r"\bwarrant\b", r"\bdo not (inform|contact)\b",
#     ],
#     "kyc_fraud": [
#         r"\bkyc\b.*\b(expire|expiring|block|suspend)\b", r"\bupdate.*kyc\b",
#         r"\bshare.*otp\b.*\bkyc\b",
#     ],
#     "investment_scam": [
#         r"\bguaranteed\b.*\breturns?\b", r"\btrading group\b", r"\bdouble.*money\b",
#         r"\bvip investment\b", r"\bcrypto\b.*\bprofit\b",
#     ],
#     "otp_fraud": [
#         r"\bshare.*otp\b", r"\bwon\b.*\b(prize|lottery|lakh)\b", r"\brefund\b.*\botp\b",
#     ],
#     "ecommerce_fraud": [
#         r"\b80% off\b", r"\bshare.*card details\b", r"\blimited stock\b.*\bpay now\b",
#     ],
# }


# def classify_rule_based(text: str) -> dict:
#     """Same return shape as ScamClassifier.classify() for drop-in compatibility."""
#     text_lower = text.lower()
#     scores = {}

#     for category, patterns in _KEYWORD_RULES.items():
#         matches = sum(1 for p in patterns if re.search(p, text_lower))
#         if matches > 0:
#             scores[category] = matches

#     if not scores:
#         return {
#             "category": "legitimate",
#             "confidence": 0.55,  # deliberately modest -- this is a fallback, not a real model
#             "is_suspicious": False,
#             "red_flags": [],
#             "all_probabilities": {"legitimate": 0.55},
#             "is_fallback_model": True,
#         }

#     top_category = max(scores, key=scores.get)
#     total_matches = sum(scores.values())
#     confidence = min(0.5 + scores[top_category] * 0.15, 0.9)

#     return {
#         "category": top_category,
#         "confidence": confidence,
#         "is_suspicious": True,
#         "red_flags": FRAUD_CATEGORIES.get(top_category, {}).get("red_flags", []),
#         "all_probabilities": {k: v / total_matches for k, v in scores.items()},
#         "is_fallback_model": True,
#     }


# if __name__ == "__main__":
#     tests = [
#         "This is Inspector Sharma from CBI. Stay on this video call, do not disconnect, transfer Rs 50000.",
#         "Your order has shipped and will arrive tomorrow.",
#         "Congratulations you won a prize! Share the OTP to claim it.",
#     ]
#     for t in tests:
#         r = classify_rule_based(t)
#         print(f"{t[:50]}... -> {r['category']} ({r['confidence']*100:.0f}%)")
"""
Lightweight rule-based fallback classifier.
Returns same shape as ScamClassifier.classify() including what_to_do.
"""

import re
from scam_corpus import get_category_info, FRAUD_CATEGORIES

_KEYWORD_RULES = {
    "digital_arrest": [
        r"\bcbi\b", r"\benforcement directorate\b", r"\bed\b", r"\bcustoms\b",
        r"\bdigital arrest\b", r"\bvideo call\b.*\b(stay|do not disconnect)\b",
        r"\bparcel.*seized\b", r"\bwarrant\b", r"\bdo not (inform|contact)\b",
    ],
    "kyc_fraud": [
        r"\bkyc\b.*\b(expire|expiring|block|suspend)\b",
        r"\bupdate.*kyc\b", r"\bshare.*otp\b.*\bkyc\b",
    ],
    "investment_scam": [
        r"\bguaranteed\b.*\breturns?\b", r"\btrading group\b",
        r"\bdouble.*money\b", r"\bvip investment\b", r"\bcrypto\b.*\bprofit\b",
    ],
    "otp_fraud": [
        r"\bshare.*otp\b", r"\bwon\b.*\b(prize|lottery|lakh)\b",
        r"\brefund\b.*\botp\b",
    ],
    "ecommerce_fraud": [
        r"\b80% off\b", r"\bshare.*card details\b",
        r"\blimited stock\b.*\bpay now\b",
    ],
}


def classify_rule_based(text: str) -> dict:
    text_lower = text.lower()
    scores = {}
    for category, patterns in _KEYWORD_RULES.items():
        matches = sum(1 for p in patterns if re.search(p, text_lower))
        if matches > 0:
            scores[category] = matches

    if not scores:
        cat_info = get_category_info("legitimate")
        return {
            "category":        "legitimate",
            "confidence":      0.55,
            "is_suspicious":   False,
            "red_flags":       [],
            "what_to_do":      [],
            "all_probabilities": {c: (0.55 if c == "legitimate" else 0.09)
                                  for c in FRAUD_CATEGORIES},
            "is_fallback_model": True,
        }

    top_category  = max(scores, key=scores.get)
    total_matches = sum(scores.values())
    confidence    = min(0.5 + scores[top_category] * 0.15, 0.9)
    cat_info      = get_category_info(top_category)

    # Build full probability dict including all categories
    all_probs = {}
    for cat in FRAUD_CATEGORIES:
        if cat in scores:
            all_probs[cat] = round(scores[cat] / total_matches * confidence, 3)
        else:
            all_probs[cat] = round((1 - confidence) / max(1, len(FRAUD_CATEGORIES) - len(scores)), 3)

    return {
        "category":        top_category,
        "confidence":      confidence,
        "is_suspicious":   True,
        "red_flags":       cat_info["red_flags"],
        "what_to_do":      cat_info["what_to_do"],
        "all_probabilities": all_probs,
        "is_fallback_model": True,
    }


if __name__ == "__main__":
    tests = [
        "This is Inspector Sharma from CBI. Stay on video call, do not disconnect.",
        "Your order has shipped and will arrive tomorrow.",
        "Congratulations you won a prize! Share the OTP to claim it.",
    ]
    for t in tests:
        r = classify_rule_based(t)
        print(f"{t[:55]}...")
        print(f"  → {r['category']} ({r['confidence']*100:.0f}%)")
        print(f"  all_probs: { {k: round(v,2) for k,v in r['all_probabilities'].items()} }")
        print()