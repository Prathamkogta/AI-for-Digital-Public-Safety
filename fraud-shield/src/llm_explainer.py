"""
LLM-powered personalised explanation for fraud detections.
Uses a locally-running Ollama model via its OpenAI-compatible API.

Install Ollama: https://ollama.com
Then pull a model:
    No GPU:  ollama pull phi4-mini
    Has GPU: ollama pull llama3.3:8b   (recommended)
    Better:  ollama pull qwen3:14b

The LLM is ONLY used to personalise explanations — it never generates
the action steps or red flag facts (those remain hardcoded in scam_corpus.py).
This eliminates hallucination risk on safety-critical advice while still
making the explanation feel tailored to the user's specific message.
"""

import requests
import json

OLLAMA_BASE_URL  = "http://localhost:11434"
OLLAMA_API_URL   = f"{OLLAMA_BASE_URL}/api/chat"

# Change this to whichever model you pulled
# Options: "phi4-mini", "llama3.3:8b", "qwen3:14b", "gemma3:12b"
OLLAMA_MODEL = "llama3.3:8b"

SYSTEM_PROMPT = """You are a fraud detection assistant helping Indian citizens understand why a message or call they received is suspicious. 

Your job is to explain in simple, clear language why the specific message provided looks like a scam, referencing actual phrases or details from the message.

STRICT RULES:
1. NEVER make up or suggest specific action steps — those will be provided separately
2. NEVER mention specific phone numbers, websites, or organizations unless they appear in the user's message
3. Keep explanation to 2-3 sentences maximum
4. Write in simple English that a non-technical person can understand
5. Be direct and calm — do not be alarmist or add dramatic language
6. If the message seems legitimate, say so briefly and clearly"""


def is_ollama_available() -> bool:
    """Check if Ollama is running locally."""
    try:
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=2)
        return response.status_code == 200
    except Exception:
        return False


def get_available_models() -> list:
    """Returns list of models currently pulled in Ollama."""
    try:
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=2)
        if response.status_code == 200:
            data = response.json()
            return [m["name"] for m in data.get("models", [])]
    except Exception:
        pass
    return []


def generate_personalised_explanation(
    user_message: str,
    category: str,
    confidence: float,
    red_flags: list,
    model: str = None,
) -> dict:
    """
    Generates a personalised explanation of why the specific user message
    is suspicious, referencing actual phrases from their text.

    Args:
        user_message: the actual text/transcript the user submitted
        category:     predicted fraud category from MuRIL classifier
        confidence:   classifier confidence 0-1
        red_flags:    list of verified red flag strings from scam_corpus
        model:        Ollama model name (defaults to OLLAMA_MODEL)

    Returns dict:
        explanation:  personalised 2-3 sentence explanation
        success:      bool
        error:        error string if failed
        model_used:   which model generated this
    """
    model = model or OLLAMA_MODEL

    # Build a tight, constrained prompt
    confidence_phrase = (
        "almost certainly" if confidence >= 0.85 else
        "very likely" if confidence >= 0.70 else
        "possibly"
    )

    category_display = category.replace("_", " ").title()
    red_flags_text   = "\n".join(f"- {f}" for f in red_flags[:3])  # max 3 flags

    user_prompt = f"""The following message was submitted for fraud analysis:

MESSAGE: "{user_message[:500]}"

Our classifier identified this as {confidence_phrase} a "{category_display}" scam (confidence: {confidence*100:.0f}%).

Known red flags for this scam type:
{red_flags_text}

In 2-3 simple sentences, explain to the person WHY their specific message looks suspicious, referencing actual words or phrases from their message where relevant. Do NOT suggest what they should do — only explain the suspicion."""

    try:
        payload = {
            "model":  model,
            "messages": [
                {"role": "system",  "content": SYSTEM_PROMPT},
                {"role": "user",    "content": user_prompt},
            ],
            "stream": False,
            "options": {
                "temperature": 0.3,   # low temp = more factual, less creative
                "num_predict": 150,   # limit to ~2-3 sentences
            },
        }

        response = requests.post(
            OLLAMA_API_URL,
            json=payload,
            timeout=120,
        )
        response.raise_for_status()
        data        = response.json()
        explanation = data["message"]["content"].strip()

        return {
            "explanation": explanation,
            "success":     True,
            "error":       None,
            "model_used":  model,
        }

    except requests.exceptions.ConnectionError:
        return {
            "explanation": None,
            "success":     False,
            "error":       "Ollama not running. Start it with: ollama serve",
            "model_used":  model,
        }
    except Exception as e:
        return {
            "explanation": None,
            "success":     False,
            "error":       str(e),
            "model_used":  model,
        }


if __name__ == "__main__":
    print("Checking Ollama availability...")
    if not is_ollama_available():
        print("Ollama not running. Start with: ollama serve")
        print("Then pull a model: ollama pull llama3.3:8b")
    else:
        models = get_available_models()
        print(f"Available models: {models}")

        # Test with a sample message
        test_msg = ("This is Inspector Sharma from CBI. Your Aadhaar is linked "
                    "to a money laundering case. Stay on this video call and do "
                    "not contact any family member.")

        result = generate_personalised_explanation(
            user_message=test_msg,
            category="digital_arrest",
            confidence=0.94,
            red_flags=[
                "Government agencies NEVER investigate over video call",
                "Real CBI never asks you to transfer money to prove innocence",
                "Being told not to contact family is an isolation tactic",
            ],
        )
        if result["success"]:
            print(f"\nModel: {result['model_used']}")
            print(f"Explanation:\n{result['explanation']}")
        else:
            print(f"Error: {result['error']}")