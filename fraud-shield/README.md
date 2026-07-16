# Citizen Fraud Shield

Conversational fraud-risk classifier. Paste a suspicious message or
describe a call, get an instant classification with explanation and
guided next steps.

## Architecture

1. **`src/scam_corpus.py`** — fraud category taxonomy (aligned with
   NCRP's published categories + the problem statement's digital arrest
   focus) and a synthetic training corpus generator
2. **`notebooks/train_scam_classifier.ipynb`** — fine-tunes MuRIL
   (Google's multilingual model for 17 Indian languages) on the corpus
3. **`src/inference.py`** — loads the trained model for local CPU inference
4. **`src/rule_based_fallback.py`** — keyword-based classifier so the UI
   works before training finishes (clearly marked as scaffolding, not
   final)
5. **`src/app.py`** — Streamlit chat interface, auto-detects whether the
   trained model is available and falls back gracefully if not

## Setup

```bash
pip install -r requirements.txt
```

## 1. Generate the training corpus

```bash
cd src
python scam_corpus.py
```

This writes `data/synthetic_scam_corpus.json` (480 examples across 6
categories: digital_arrest, kyc_fraud, investment_scam, otp_fraud,
ecommerce_fraud, legitimate).

**Strongly recommended:** augment this with LLM-generated examples for
better linguistic variety. `scam_corpus.py` has a
`generate_with_llm_prompt(category, n)` helper that builds a ready-to-use
prompt — run it through Claude (or another LLM) for each category, parse
the JSON output, and merge it into the corpus before training. Template
-based generation alone gives decent coverage but limited phrasing
diversity; the classifier will generalize better with LLM augmentation.

## 2. Train on Colab

1. Upload `notebooks/train_scam_classifier.ipynb` to Google Colab
2. Upload your `synthetic_scam_corpus.json` to
   `MyDrive/ps6-fraud-shield/data/synthetic_scam_corpus.json`
3. Run all cells (GPU runtime required — Runtime > Change runtime type > T4 GPU)
4. Download the resulting `scam_classifier_final/` folder and place it
   at `models/scam_classifier_final/` in your local repo

Training 5 epochs on ~480-1000 examples takes roughly 10-20 minutes on
a T4.

## 3. Run the demo

```bash
cd src
streamlit run app.py
```

The app automatically detects whether the trained model exists:
- **If trained:** uses `inference.ScamClassifier` (MuRIL)
- **If not yet trained:** falls back to `rule_based_fallback.py` so you
  can develop/demo the UI in parallel with training. The sidebar always
  shows which classifier is active — **do not present the fallback as
  your final model to judges**, it's scaffolding only.

## Data honesty note

No public dataset of real scam call transcripts or victim messages
exists. The training corpus is synthetic, built from documented scam
PATTERNS (MHA/I4C public advisories describing how digital arrest, KYC
fraud, etc. scams operate), not scraped from real victims. State this
explicitly in your presentation — it demonstrates you understood the
data constraint and solved it responsibly, without using or exposing
any real victim information.

## Language coverage

MuRIL supports 17 Indian languages out of the box. Start by validating
strong performance on English + Hindi (your synthetic corpus is
currently English-only — generate Hindi-translated versions of each
template, or use IndicTrans2 to machine-translate the corpus, before
fine-tuning for Hindi support). Don't claim "12 regional languages" in
your demo unless you've actually validated each one works — judges may
test live, and a confident demo in 2 languages beats a shaky claim
across 12.

## Metrics that matter for judging

Per the evaluation focus ("false positive rate for citizen-facing tools
must be very low"), the notebook's evaluation step reports a full
per-category classification report. Pay particular attention to:
- **Precision on the `legitimate` class** — this is your false positive
  rate proxy. A tool that flags real messages as scams will be ignored
  or distrusted quickly.
- **Recall on `digital_arrest`** specifically — per the problem
  statement, this is the highest-stakes category (psychological hostage
  situations, largest reported financial losses), so missing one here
  is costlier than missing other categories.
