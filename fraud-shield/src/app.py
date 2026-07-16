# """
# Citizen Fraud Shield — Conversational fraud-risk assessment chatbot.

# Run locally with: streamlit run app.py

# Tries to load the trained MuRIL classifier first; falls back to a
# simple rule-based classifier if the model hasn't been trained yet, so
# the UI is demoable from day one. The sidebar always shows which
# classifier is currently active -- be transparent about this in your
# demo if you haven't finished training yet.
# """

# import streamlit as st

# from rule_based_fallback import classify_rule_based

# st.set_page_config(page_title="Citizen Fraud Shield", page_icon="\U0001F6E1\ufe0f", layout="centered")


# @st.cache_resource
# def load_classifier():
#     try:
#         from inference import ScamClassifier
#         return ScamClassifier(), "trained"
#     except (FileNotFoundError, ImportError, ModuleNotFoundError):
#         # FileNotFoundError: torch/transformers installed but model not trained yet
#         # ImportError/ModuleNotFoundError: torch/transformers not installed yet
#         return None, "fallback"


# CATEGORY_LABELS = {
#     "digital_arrest": "Digital arrest scam",
#     "kyc_fraud": "KYC fraud",
#     "investment_scam": "Investment scam",
#     "otp_fraud": "OTP fraud",
#     "ecommerce_fraud": "E-commerce fraud",
#     "legitimate": "No fraud indicators detected",
# }

# NCRP_REPORT_URL = "https://cybercrime.gov.in"
# NCRP_HELPLINE = "1930"


# def render_result(result: dict):
#     category = result["category"]
#     label = CATEGORY_LABELS.get(category, category)
#     confidence = result["confidence"]

#     if result["is_suspicious"]:
#         st.markdown(
#             f"""
#             <div style="background:#FCEBEB;border:1.5px solid #A32D2D;border-radius:12px;padding:16px 20px;margin-bottom:12px;">
#                 <div style="font-size:13px;color:#A32D2D;font-weight:500;">VERDICT</div>
#                 <div style="font-size:22px;color:#A32D2D;font-weight:500;">⚠ Likely {label}</div>
#                 <div style="font-size:13px;color:#A32D2D;margin-top:4px;">Confidence: {confidence*100:.0f}%</div>
#             </div>
#             """,
#             unsafe_allow_html=True,
#         )

#         if result["red_flags"]:
#             st.markdown("**Why this looks suspicious:**")
#             for flag in result["red_flags"]:
#                 st.markdown(f"- {flag}")

#         st.markdown("**What to do:**")
#         st.markdown(
#             f"""
#             - Do not transfer any money or share OTP/PIN/passwords
#             - Do not stay on the call if pressured to keep video on or stay silent
#             - Verify independently: call the organization back using a number from their official website, not the number that called you
#             - Report this to the National Cyber Crime Reporting Portal: [{NCRP_REPORT_URL}]({NCRP_REPORT_URL}) or call the helpline **{NCRP_HELPLINE}**
#             """
#         )
#     else:
#         st.markdown(
#             f"""
#             <div style="background:#E1F5EE;border:1.5px solid #0F6E56;border-radius:12px;padding:16px 20px;margin-bottom:12px;">
#                 <div style="font-size:13px;color:#0F6E56;font-weight:500;">VERDICT</div>
#                 <div style="font-size:22px;color:#0F6E56;font-weight:500;">No fraud indicators detected</div>
#                 <div style="font-size:13px;color:#0F6E56;margin-top:4px;">Confidence: {confidence*100:.0f}%</div>
#             </div>
#             """,
#             unsafe_allow_html=True,
#         )
#         st.caption(
#             "This is a screening aid, not a guarantee. If anything about the message "
#             "still feels off, trust that instinct and verify independently."
#         )


# def main():
#     st.title("Citizen Fraud Shield")
#     st.caption(
#         "Paste a suspicious message, or describe a call you received, to check for fraud risk indicators."
#     )

#     classifier, mode = load_classifier()

#     if mode == "fallback":
#         st.warning(
#             "Running on the rule-based fallback classifier (the trained MuRIL model "
#             "hasn't been loaded yet — see fraud-shield/README.md). Results here are "
#             "for UX/demo purposes only, not the final model.",
#             icon="\u26a0\ufe0f",
#         )

#     user_input = st.text_area(
#         "Paste the message, or describe what the call/message said:",
#         height=120,
#         placeholder="Example: 'This is CBI calling, your parcel was seized, stay on video call...'",
#     )

#     if st.button("Check this", type="primary"):
#         if not user_input.strip():
#             st.error("Please enter a message or description first.")
#         else:
#             with st.spinner("Analyzing..."):
#                 if mode == "trained":
#                     result = classifier.classify(user_input)
#                 else:
#                     result = classify_rule_based(user_input)

#             render_result(result)

#             with st.expander("See full probability breakdown"):
#                 for cat, prob in sorted(result["all_probabilities"].items(), key=lambda x: -x[1]):
#                     st.progress(prob, text=f"{CATEGORY_LABELS.get(cat, cat)}: {prob*100:.0f}%")

#     st.divider()
#     st.subheader("Common scam patterns to know")
#     cols = st.columns(2)
#     patterns = [
#         ("Digital arrest", "Fake CBI/ED/police officers threatening arrest over video call, demanding money to 'prove innocence'."),
#         ("KYC fraud", "Fake bank/wallet messages claiming your KYC will expire, asking for OTP or a link click."),
#         ("Investment scam", "WhatsApp/Telegram groups promising guaranteed high returns on crypto or stock trading."),
#         ("OTP fraud", "Fake prize/refund/delivery messages asking you to share an OTP."),
#     ]
#     for i, (title, desc) in enumerate(patterns):
#         with cols[i % 2]:
#             st.markdown(f"**{title}**")
#             st.caption(desc)

#     with st.sidebar:
#         st.header("About this tool")
#         st.markdown(
#             f"""
#             **Active classifier:** {'MuRIL (fine-tuned)' if mode == 'trained' else 'Rule-based fallback'}

#             **Training data note**
#             The classifier is trained on a synthetic corpus built from
#             documented scam patterns (MHA/I4C public advisories), not real
#             victim data or scraped transcripts — no real victim information
#             was used or exposed.

#             **Languages**
#             Currently English. Hindi and regional language support via
#             MuRIL/IndicTrans2 is in progress — see README.md.

#             **Emergency**
#             If you've already sent money, call **1930** (National Cyber
#             Crime Helpline) immediately — faster reporting improves the
#             chance of fund recovery.
#             """
#         )


# if __name__ == "__main__":
#     main()

"""
Citizen Fraud Shield — Fraud risk assessment with text + audio input.
Run: streamlit run app.py

Install requirements:
    pip install streamlit torch transformers openai-whisper streamlit-audiorecorder
    ffmpeg: winget install ffmpeg (Windows) / brew install ffmpeg (Mac)

Start Ollama for LLM explanations (optional):
    ollama serve   (in a separate terminal)
    ollama pull phi4-mini
"""

import os
import sys
import traceback
import streamlit as st
from pathlib import Path

st.set_page_config(
    page_title="Citizen Fraud Shield",
    page_icon="🛡️",
    layout="centered"
)

# ── Path resolution ───────────────────────────────────────────────────────────
try:
    SRC_DIR    = Path(sys.argv[0]).resolve().parent
    MODELS_DIR = SRC_DIR.parent / "models" / "scam_classifier_final"
except Exception:
    MODELS_DIR = Path(os.getcwd()).parent / "models" / "scam_classifier_final"

# ── Constants ─────────────────────────────────────────────────────────────────
CATEGORY_LABELS = {
    "digital_arrest":  "Digital Arrest Scam",
    "kyc_fraud":       "KYC Fraud",
    "investment_scam": "Investment Scam",
    "otp_fraud":       "OTP Fraud",
    "ecommerce_fraud": "E-commerce Fraud",
    "legitimate":      "No Fraud Indicators Detected",
}

CATEGORY_ICONS = {
    "digital_arrest":  "🚨",
    "kyc_fraud":       "🏦",
    "investment_scam": "📈",
    "otp_fraud":       "🔢",
    "ecommerce_fraud": "🛒",
    "legitimate":      "✅",
}

NCRP_URL      = "https://cybercrime.gov.in"
NCRP_HELPLINE = "1930"


# ── Availability checks ───────────────────────────────────────────────────────

def check_whisper() -> tuple:
    """
    Returns (available: bool, reason: str).
    Checks openai-whisper package AND ffmpeg separately
    so we can give a precise error message for each.
    """
    try:
        import whisper  # noqa — package name: openai-whisper, import name: whisper
    except ImportError:
        return False, "openai-whisper not installed — run: pip install openai-whisper"

    try:
        import subprocess
        r = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True,
            timeout=5
        )
        if r.returncode == 0:
            return True, "OK"
        else:
            return False, "ffmpeg returned non-zero exit code"
    except FileNotFoundError:
        return False, (
            "ffmpeg not found in PATH. "
            "Install: winget install ffmpeg (Windows) / brew install ffmpeg (Mac). "
            "Then RESTART your terminal before running Streamlit again."
        )
    except Exception as e:
        return False, f"ffmpeg check failed: {e}"


def check_audiorecorder() -> bool:
    try:
        import audiorecorder  # noqa
        return True
    except ImportError:
        return False


def check_ollama() -> tuple:
    """
    Returns (running: bool, model_name: str or None).
    Scans available pulled models and returns the best one found.
    """
    try:
        import requests
        r = requests.get("http://localhost:11434/api/tags", timeout=2)
        if r.status_code != 200:
            return False, None
        models = [m["name"] for m in r.json().get("models", [])]
        preferred = ["phi4-mini", "llama3.3:8b", "qwen3:14b", "gemma3:12b"]
        for pref in preferred:
            for available in models:
                if pref in available:
                    return True, available
        if models:
            return True, models[0]
        return True, None   # Ollama running but no model pulled yet
    except Exception:
        return False, None


# ── Classifier loader ─────────────────────────────────────────────────────────

@st.cache_resource(show_spinner=False)
def load_classifier():
    """Returns (classifier_or_None, mode_string)."""
    if not MODELS_DIR.exists():
        return None, "fallback"
    try:
        from inference import ScamClassifier
        return ScamClassifier(model_dir=MODELS_DIR), "trained"
    except (FileNotFoundError, ImportError, ModuleNotFoundError):
        return None, "fallback"
    except Exception as e:
        print(f"[classifier] Error: {e}")
        traceback.print_exc()
        return None, "fallback"


# ── Classification ────────────────────────────────────────────────────────────

def run_classification(text: str) -> tuple:
    classifier, mode = load_classifier()
    if mode == "trained":
        try:
            return classifier.classify(text), "trained"
        except Exception as e:
            print(f"[classify] Error: {e}")
    from rule_based_fallback import classify_rule_based
    return classify_rule_based(text), "fallback"


# ── Transcription ─────────────────────────────────────────────────────────────

def transcribe(audio_bytes: bytes, extension: str) -> dict:
    try:
        from audio_transcriber import transcribe_audio_file
        return transcribe_audio_file(audio_bytes, extension)
    except Exception as e:
        return {
            "success": False,
            "error":   str(e),
            "text":    "",
            "language":"unknown",
        }


# ── UI components ─────────────────────────────────────────────────────────────

def render_verdict(result: dict):
    category   = result.get("category", "unknown")
    label      = CATEGORY_LABELS.get(category, category)
    confidence = result.get("confidence", 0.0)
    icon       = CATEGORY_ICONS.get(category, "⚠️")

    if result.get("is_suspicious"):
        st.markdown(
            f"""<div style="background:#FCEBEB;border:1.5px solid #A32D2D;
                            border-radius:12px;padding:18px 22px;margin-bottom:14px;">
                  <div style="font-size:11px;color:#A32D2D;font-weight:600;
                              text-transform:uppercase;letter-spacing:.05em;">Verdict</div>
                  <div style="font-size:24px;color:#A32D2D;font-weight:600;margin:6px 0;">
                    {icon} {label}
                  </div>
                  <div style="font-size:13px;color:#A32D2D;">
                    Confidence: {confidence*100:.0f}%
                  </div>
                </div>""",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"""<div style="background:#E1F5EE;border:1.5px solid #0F6E56;
                            border-radius:12px;padding:18px 22px;margin-bottom:14px;">
                  <div style="font-size:11px;color:#0F6E56;font-weight:600;
                              text-transform:uppercase;letter-spacing:.05em;">Verdict</div>
                  <div style="font-size:24px;color:#0F6E56;font-weight:600;margin:6px 0;">
                    {icon} {label}
                  </div>
                  <div style="font-size:13px;color:#0F6E56;">
                    Confidence: {confidence*100:.0f}%
                  </div>
                </div>""",
            unsafe_allow_html=True,
        )
        st.caption(
            "This is a screening aid, not a guarantee. "
            "If anything still feels off, verify independently."
        )


def render_explanation(result: dict, user_text: str):
    """LLM-personalised explanation if Ollama running, else static red flags."""
    if not result.get("is_suspicious"):
        return

    ollama_ok, model_name = check_ollama()

    if ollama_ok and model_name:
        with st.spinner(f"Generating personalised explanation ({model_name})..."):
            try:
                from llm_explainer import generate_personalised_explanation
                llm_result = generate_personalised_explanation(
                    user_message=user_text,
                    category=result["category"],
                    confidence=result["confidence"],
                    red_flags=result.get("red_flags", []),
                    model=model_name,
                )
                if llm_result["success"]:
                    st.markdown("**🔍 Why this specific message looks suspicious:**")
                    st.info(llm_result["explanation"])
                    st.caption(
                        f"Explanation by {llm_result['model_used']} (running locally)"
                    )
                    return
                else:
                    st.caption(f"LLM explanation failed: {llm_result['error']}")
            except Exception as e:
                st.caption(f"LLM error: {e}")

    elif ollama_ok and not model_name:
        st.caption(
            "Ollama is running but no model is pulled. "
            "Run in a terminal: `ollama pull phi4-mini`"
        )

    # Static red flags fallback
    flags = result.get("red_flags", [])
    if flags:
        st.markdown("**🚩 Why this looks suspicious:**")
        for flag in flags:
            st.markdown(f"- {flag}")
    else:
        st.markdown("**🚩 This message matches known fraud patterns.**")

    if not ollama_ok:
        st.caption(
            "💡 For personalised AI explanations referencing your exact message: "
            "run `ollama serve` in a terminal, then reload this page."
        )


def render_what_to_do(result: dict):
    steps = result.get("what_to_do", [])
    if not steps:
        return
    st.markdown("**✅ What to do:**")
    for step in steps:
        st.markdown(f"- {step}")
    if result.get("is_suspicious"):
        st.markdown(
            f"- **Report:** [{NCRP_URL}]({NCRP_URL}) "
            f"or call helpline **{NCRP_HELPLINE}**"
        )


def render_probability_breakdown(result: dict):
    """
    Shows ALL 6 categories including legitimate.
    Seeds all categories at 0.0 first so legitimate always appears
    even if the model output didn't include it explicitly.
    Also detects uniform distribution (fallback model) and warns the user.
    """
    with st.expander("📊 Full probability breakdown (all categories)"):

        # Seed all 6 categories at 0.0
        all_probs = {cat: 0.0 for cat in CATEGORY_LABELS}

        # Fill from model output
        for cat, prob in result.get("all_probabilities", {}).items():
            if cat in all_probs:
                all_probs[cat] = float(prob)

        # Detect uniform distribution = fallback model running
        values     = list(all_probs.values())
        is_uniform = (max(values) - min(values)) < 0.02 if values else False
        if is_uniform:
            st.caption(
                "⚠️ All probabilities are nearly equal — the trained MuRIL "
                "model is not loaded (using rule-based fallback). "
                f"Expected model folder: `{MODELS_DIR}`"
            )

        sorted_probs = sorted(all_probs.items(), key=lambda x: -x[1])
        for cat, prob in sorted_probs:
            label    = CATEGORY_LABELS.get(cat, cat)
            icon     = CATEGORY_ICONS.get(cat, "•")
            is_top   = (cat == result.get("category"))
            bar_text = (
                f"{icon} **{label}** — {prob*100:.1f}%"
                if is_top else
                f"{icon} {label} — {prob*100:.1f}%"
            )
            st.progress(float(min(max(prob, 0.0), 1.0)), text=bar_text)


def render_audio_section():
    """
    Renders audio upload + live recording UI.
    Returns transcript string or None.
    Gives precise install/setup instructions for each missing component.
    """
    whisper_ok, whisper_reason = check_whisper()
    audiorecorder_ok           = check_audiorecorder()

    st.markdown("##### 🎙️ Or use audio input")

    if not whisper_ok:
        if "openai-whisper not installed" in whisper_reason:
            st.info(
                "**Audio transcription not enabled.**\n\n"
                "Run this in your terminal then restart Streamlit:\n"
                "```\npip install openai-whisper\n```",
                icon="ℹ️"
            )
        elif "PATH" in whisper_reason or "not found in PATH" in whisper_reason:
            st.warning(
                "**ffmpeg is installed but not found in PATH.**\n\n"
                "You need to **close this terminal and open a new one** "
                "after installing ffmpeg for the PATH update to take effect. "
                "Then run `streamlit run app.py` again.\n\n"
                "Verify in a new terminal: `ffmpeg -version`",
                icon="⚠️"
            )
        else:
            st.info(f"Audio not available: {whisper_reason}", icon="ℹ️")
        return None

    tab_upload, tab_record = st.tabs(["📁 Upload audio file", "🎤 Record live"])
    transcript = None

    with tab_upload:
        uploaded_audio = st.file_uploader(
            "Upload a call recording or voice message",
            type=["mp3", "wav", "m4a", "ogg", "webm", "mp4"],
            key="audio_upload",
        )
        if uploaded_audio is not None:
            st.audio(uploaded_audio)
            if st.button("Transcribe uploaded audio", key="btn_transcribe_upload"):
                with st.spinner(
                    "Transcribing (first run downloads Whisper model ~150MB)..."
                ):
                    ext    = "." + uploaded_audio.name.split(".")[-1]
                    result = transcribe(uploaded_audio.read(), ext)

                if result["success"] and result["text"]:
                    transcript = result["text"]
                    st.session_state["audio_transcript"] = transcript
                    st.success(f"Language detected: **{result['language']}**")
                    st.markdown(f"**Transcript:** {transcript}")
                elif not result["success"]:
                    st.error(f"Transcription failed: {result['error']}")
                else:
                    st.warning("No speech detected in this audio.")

    with tab_record:
        if not audiorecorder_ok:
            st.info(
                "Live recording requires one more package:\n"
                "```\npip install streamlit-audiorecorder\n```",
                icon="ℹ️"
            )
        else:
            try:
                from audiorecorder import audiorecorder
                st.caption("Click mic to start, click again to stop.")
                audio_data = audiorecorder(
                    "🎤 Start", "⏹ Stop", key="live_recorder"
                )
                if audio_data and len(audio_data) > 0:
                    st.audio(audio_data.export().read(), format="audio/wav")
                    if st.button("Transcribe recording", key="btn_transcribe_live"):
                        with st.spinner("Transcribing..."):
                            wav_bytes = audio_data.export(format="wav").read()
                            result    = transcribe(wav_bytes, ".wav")
                        if result["success"] and result["text"]:
                            transcript = result["text"]
                            st.session_state["audio_transcript"] = transcript
                            st.success(f"Language: **{result['language']}**")
                            st.markdown(f"**Transcript:** {transcript}")
                        elif not result["success"]:
                            st.error(f"Transcription failed: {result['error']}")
                        else:
                            st.warning("No speech detected.")
            except Exception as e:
                st.error(f"Audio recorder error: {e}")

    return st.session_state.get("audio_transcript")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    st.title("🛡️ Citizen Fraud Shield")
    st.caption(
        "Paste a suspicious message, describe a call, or upload/record audio "
        "— get instant AI-powered fraud risk assessment."
    )

    classifier, mode      = load_classifier()
    whisper_ok, _         = check_whisper()
    audiorecorder_ok      = check_audiorecorder()
    ollama_ok, model_name = check_ollama()

    # ── Sidebar ───────────────────────────────────────────────────────────────
    with st.sidebar:
        st.header("Status")

        # Classifier
        if mode == "trained":
            st.markdown("**Classifier:** ✅ MuRIL (fine-tuned)")
        else:
            st.markdown("**Classifier:** ⚠️ Rule-based fallback")
            st.caption(
                f"Trained model not found.\n"
                f"Expected: `{MODELS_DIR}`\n\n"
                "Train using train_scam_classifier.ipynb on Colab."
            )

        # Audio
        st.markdown(
            f"**Whisper (audio):** "
            f"{'✅ Available' if whisper_ok else '⚠️ Not available'}"
        )
        if not whisper_ok:
            st.caption("pip install openai-whisper  (then restart terminal + Streamlit)")

        # Live recording
        st.markdown(
            f"**Live recording:** "
            f"{'✅ Available' if audiorecorder_ok else '⚠️ Not installed'}"
        )
        if not audiorecorder_ok:
            st.caption("pip install streamlit-audiorecorder")

        # Ollama / LLM
        if ollama_ok and model_name:
            st.markdown(f"**Local LLM:** ✅ {model_name}")
        elif ollama_ok and not model_name:
            st.markdown("**Local LLM:** ⚠️ Ollama running, no model pulled")
            st.caption("Run: ollama pull phi4-mini")
        else:
            st.markdown("**Local LLM:** ⚠️ Ollama not running")
            st.caption(
                "Run `ollama serve` in a separate terminal "
                "for personalised AI explanations"
            )

        st.divider()
        st.markdown("**Categories detected:**")
        for cat, label in CATEGORY_LABELS.items():
            st.markdown(f"{CATEGORY_ICONS.get(cat, '•')} {label}")

        st.divider()
        st.markdown(f"**Emergency helpline:** {NCRP_HELPLINE}")
        st.markdown(f"[Report fraud online]({NCRP_URL})")

    # ── Text input ────────────────────────────────────────────────────────────
    st.subheader("📝 Paste or describe the suspicious message / call")

    text_input = st.text_area(
        label="Type or paste here:",
        height=130,
        placeholder=(
            "Example: 'This is CBI officer Sharma calling. "
            "Your Aadhaar is linked to a money laundering case. "
            "Stay on this video call and do not contact anyone...'"
        ),
        key="text_input",
    )

    # ── Audio input ───────────────────────────────────────────────────────────
    st.divider()
    try:
        audio_transcript = render_audio_section()
    except Exception as e:
        st.warning(f"Audio section error: {e}")
        audio_transcript = None

    # Use audio transcript if available, else typed text
    final_text = (
        audio_transcript if audio_transcript
        else text_input.strip() if text_input
        else ""
    )

    if audio_transcript and text_input.strip():
        st.info("Using audio transcript for analysis (both inputs provided).")

    # ── Analyse button ────────────────────────────────────────────────────────
    st.divider()
    if not st.button("🔍 Analyse", type="primary", use_container_width=True):
        return

    if not final_text:
        st.error("Please enter text or provide an audio input first.")
        return

    if mode == "fallback":
        st.warning(
            "Using rule-based fallback — results are approximate. "
            "Train the MuRIL model for accurate multi-class detection.",
            icon="⚠️"
        )

    with st.spinner("Analysing..."):
        try:
            result, used_mode = run_classification(final_text)
        except Exception as e:
            st.error(f"Classification error: {e}")
            traceback.print_exc()
            return

    if audio_transcript:
        with st.expander("📄 Text analysed (from audio transcript)"):
            st.write(audio_transcript)

    render_verdict(result)
    render_explanation(result, final_text)

    if result.get("is_suspicious"):
        st.divider()
        render_what_to_do(result)

    render_probability_breakdown(result)

    # ── Awareness section ─────────────────────────────────────────────────────
    st.divider()
    st.subheader("📚 Common scam patterns to know")
    cols = st.columns(2)
    awareness = [
        (
            "🚨 Digital arrest",
            "Fake CBI/ED officers trap you on a video call. "
            "No such legal process exists in India.",
        ),
        (
            "🏦 KYC fraud",
            "Fake bank messages say your KYC will expire. "
            "Banks NEVER ask for OTP over call/SMS.",
        ),
        (
            "📈 Investment scam",
            "WhatsApp groups promise guaranteed returns. "
            "No legitimate investment guarantees this.",
        ),
        (
            "🔢 OTP fraud",
            "Fake prize/refund calls ask for your OTP. "
            "Never share it — ever.",
        ),
    ]
    for i, (title, desc) in enumerate(awareness):
        with cols[i % 2]:
            st.markdown(f"**{title}**")
            st.caption(desc)


if __name__ == "__main__":
    main()