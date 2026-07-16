"""
Synthetic scam corpus + dynamic red flags and action steps per category.

Red flags: WHY this message/call is suspicious (category-specific)
Actions:   WHAT TO DO for this specific scam type (category-specific)
Both are curated templates — intentionally not LLM-generated at runtime
since you don't want hallucinated legal advice shown to fraud victims.
"""

import random
import json
from pathlib import Path

random.seed(42)

FRAUD_CATEGORIES = {
    "digital_arrest": {
        "description": (
            "Fraudster impersonates CBI/ED/Customs/police officer, claims the "
            "victim is involved in a crime (parcel/money laundering), demands "
            "the victim stay on video call, demands money transfer to prove innocence."
        ),
        "templates": [
            "This is {officer_title} {officer_name} from {agency}. A parcel in your name containing illegal items has been seized at {location}. You are under investigation. Do not disconnect this call or you will be arrested immediately.",
            "Your Aadhaar number is linked to a money laundering case under investigation by {agency}. You must stay on this video call and transfer Rs {amount} to a safe government account to prove your innocence, or a warrant will be issued.",
            "{agency} has flagged your bank account in a cybercrime case. To avoid digital arrest, you must not inform any family member and must follow our verification process immediately on this call.",
            "We are conducting a confidential investigation under court orders. Switch on your camera now and do not leave the frame. Any attempt to contact a lawyer will be considered obstruction.",
        ],
        "red_flags": [
            "Government agencies NEVER investigate or arrest citizens over a video call",
            "Real CBI/ED/police NEVER ask you to transfer money to prove your innocence",
            "Being told not to contact family or a lawyer is a deliberate isolation tactic",
            "Real legal processes always involve written notices — not phone threats",
            "No government agency conducts 'digital arrests' — this term does not exist in Indian law",
        ],
        "what_to_do": [
            "Hang up immediately — you are NOT legally obligated to stay on the call",
            "Call a family member or trusted person right away",
            "Verify by calling the agency directly using numbers from their OFFICIAL website",
            "Do NOT transfer any money under any circumstances",
            "File a complaint at cybercrime.gov.in or call helpline 1930",
            "If you feel unsafe, call 112 (emergency) immediately",
        ],
    },
    "kyc_fraud": {
        "description": (
            "Fraudster claims the victim's bank/wallet KYC has expired or will be "
            "blocked, sends a fake link or asks for OTP/PIN to update it."
        ),
        "templates": [
            "Dear customer, your {bank_name} account KYC will expire today. Click {link} immediately to avoid account suspension.",
            "Your {wallet_name} wallet will be permanently blocked in 2 hours due to incomplete KYC. Update now: {link}",
            "This is {bank_name} customer care. Please share the OTP sent to your phone to complete your urgent KYC verification.",
        ],
        "red_flags": [
            "Banks NEVER ask for OTP, PIN, or password over a call or SMS",
            "Urgency + threat of immediate account block is a classic pressure tactic",
            "Legitimate KYC updates happen at bank branches or official apps — never via random SMS links",
            "If you received this as an SMS, the sender ID is likely spoofed",
        ],
        "what_to_do": [
            "Do NOT click any link in the message",
            "Do NOT share the OTP with anyone — not even someone claiming to be your bank",
            "Call your bank's official customer care number (printed on your card or official website)",
            "Visit your bank branch directly if KYC update is actually needed",
            "Report the number/link at cybercrime.gov.in",
        ],
    },
    "investment_scam": {
        "description": (
            "Promises unrealistically high returns via stock tips, crypto trading "
            "groups, or guaranteed investment schemes, often via WhatsApp/Telegram."
        ),
        "templates": [
            "Join our exclusive trading group — guaranteed {percent}% returns in {days} days. Limited seats, deposit now via {link}.",
            "Our AI trading bot has generated {percent}% profit this month for all members. Start with just Rs {amount} and withdraw anytime.",
            "Congratulations! You have been selected for our VIP investment circle. Initial deposit of Rs {amount} guarantees doubled returns by next week.",
        ],
        "red_flags": [
            "No legitimate investment can guarantee fixed high returns — this is illegal in India",
            "SEBI-registered advisors never solicit clients via WhatsApp or Telegram groups",
            "'Limited seats' and 'act now' pressure are manipulation tactics",
            "If they show you fake profit screenshots, those are fabricated to build trust",
        ],
        "what_to_do": [
            "Do NOT deposit any money",
            "Verify any investment advisor's SEBI registration at sebi.gov.in",
            "Leave the WhatsApp/Telegram group immediately",
            "Report the group/number to SEBI at scores.sebi.gov.in",
            "File a complaint at cybercrime.gov.in or call 1930",
        ],
    },
    "otp_fraud": {
        "description": (
            "Fraudster requests OTP under various pretexts — refund processing, "
            "prize claim, delivery confirmation, or account verification."
        ),
        "templates": [
            "Congratulations, you have won a {prize} from {company}! Share the OTP sent to your number to claim it.",
            "Your refund of Rs {amount} from {company} is pending. Share the OTP to process it immediately.",
            "This is {company} delivery executive. Share the OTP to confirm your package delivery.",
        ],
        "red_flags": [
            "No legitimate company ever needs your OTP to GIVE you money or a delivery",
            "OTPs are generated by YOUR bank to verify YOUR actions — sharing them hands control to the fraudster",
            "Prize claims that require OTP sharing are always scams",
            "Real delivery executives never need an OTP — they bring the package to your door",
        ],
        "what_to_do": [
            "NEVER share an OTP with anyone — not even someone claiming to be from your bank or company",
            "Hang up and call the company back on their official number",
            "If you already shared an OTP, call your bank immediately to block transactions",
            "Report at cybercrime.gov.in or call 1930",
        ],
    },
    "ecommerce_fraud": {
        "description": (
            "Fake online stores, non-delivery after payment, or fake customer "
            "care numbers found via search engines."
        ),
        "templates": [
            "Huge discount! {product} at 80% off, only on {fake_site}. Limited stock, pay now via UPI to confirm order.",
            "This is {company} customer care regarding your complaint. To process your refund, please share your card details for verification.",
        ],
        "red_flags": [
            "Legitimate customer care NEVER asks for full card number, CVV, or expiry over phone",
            "Deep discounts on unfamiliar sites with only UPI payment (no COD) is a classic scam pattern",
            "Fake customer care numbers often appear in Google search results — always use the number on the company's official website",
            "If you found the number by searching, verify it on the brand's official website before calling",
        ],
        "what_to_do": [
            "Do NOT share card number, CVV, expiry, or OTP with anyone",
            "Use only official website/app for customer care contact details",
            "For refund disputes, raise a complaint through the official app's help section",
            "Report fake sites/numbers at cybercrime.gov.in",
            "For UPI fraud, contact your bank and file complaint at NPCI: npci.org.in",
        ],
    },
    "legitimate": {
        "description": "Normal, non-fraudulent messages for contrast in training.",
        "templates": [
            "Hi, this is {agency} confirming your appointment for {date}. Please bring your ID proof.",
            "Your order from {company} has been shipped and will arrive by {date}. Track it on our official app.",
            "Reminder: your {bank_name} credit card bill of Rs {amount} is due on {date}. Pay via your bank's official app.",
        ],
        "red_flags": [],
        "what_to_do": [],
    },
}

_FILLERS = {
    "officer_title": ["Inspector", "Sub-Inspector", "Senior Officer", "DCP"],
    "officer_name":  ["R. Sharma", "A. Kumar", "S. Verma", "P. Singh"],
    "agency":        ["CBI", "Enforcement Directorate", "Customs Department",
                      "Mumbai Cyber Crime Cell", "Delhi Police Cyber Cell"],
    "location":      ["Mumbai Airport Customs", "Delhi Cargo Terminal", "Chennai Port"],
    "amount":        ["25,000", "50,000", "1,00,000", "2,50,000"],
    "bank_name":     ["SBI", "HDFC Bank", "ICICI Bank", "Axis Bank", "PNB"],
    "wallet_name":   ["Paytm", "PhonePe", "Google Pay"],
    "link":          ["bit.ly/kyc-update-2026", "secure-bank-verify.com", "kyc-portal-update.in"],
    "percent":       ["40", "60", "80", "100"],
    "days":          ["7", "10", "15"],
    "prize":         ["iPhone 17", "Rs 10 lakh lottery", "gold coin", "smart TV"],
    "company":       ["Amazon", "Flipkart", "BlueDart", "Delhivery"],
    "fake_site":     ["megasale-deals.in", "shop-discount-hub.com"],
    "product":       ["smartphone", "laptop", "smartwatch"],
    "date":          ["Monday", "this Friday", "tomorrow"],
}


def _fill_template(template: str) -> str:
    result = template
    for key, options in _FILLERS.items():
        placeholder = "{" + key + "}"
        if placeholder in result:
            result = result.replace(placeholder, random.choice(options))
    return result


def generate_synthetic_corpus(n_per_category: int = 80) -> list:
    rows = []
    for category, info in FRAUD_CATEGORIES.items():
        for _ in range(n_per_category):
            template = random.choice(info["templates"])
            text = _fill_template(template)
            rows.append({
                "text":       text,
                "category":   category,
                "red_flags":  info["red_flags"],
                "what_to_do": info["what_to_do"],
            })
    random.shuffle(rows)
    return rows


def get_category_info(category: str) -> dict:
    """
    Returns red_flags and what_to_do for a given category.
    Called by inference.py to attach dynamic guidance to classifier output.
    """
    info = FRAUD_CATEGORIES.get(category, {})
    return {
        "red_flags":  info.get("red_flags", []),
        "what_to_do": info.get("what_to_do", []),
        "description": info.get("description", ""),
    }


def save_corpus(rows: list, out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)
    print(f"Saved {len(rows)} examples to {out_path}")


def generate_with_llm_prompt(category: str, n: int = 20) -> str:
    info = FRAUD_CATEGORIES[category]
    return (
        f"Generate {n} realistic but clearly FICTIONAL example scam messages "
        f"for the '{category}' fraud category, used ONLY to train a fraud "
        f"detection classifier for a public safety hackathon project.\n\n"
        f"Category description: {info['description']}\n\n"
        f"Vary phrasing, names, amounts, and structure significantly. "
        f"Include SMS-style and call-transcript-style examples. "
        f"Output as a JSON list of strings only, no other text."
    )


if __name__ == "__main__":
    corpus = generate_synthetic_corpus(n_per_category=80)
    out_path = Path(__file__).resolve().parent.parent / "data" / "synthetic_scam_corpus.json"
    save_corpus(corpus, out_path)
    from collections import Counter
    print("Category distribution:", Counter(r["category"] for r in corpus))