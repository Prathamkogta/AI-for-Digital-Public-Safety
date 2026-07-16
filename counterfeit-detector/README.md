# Counterfeit Currency Identification Agent

Computer vision system for identifying fake Indian banknotes, with a
security-feature inspection guide for manual verification.

## Architecture

**Stage 1 — Global classifier** (`src/model.py`: `CounterfeitDetector`)
EfficientNet-B0 backbone, fine-tuned on labelled real/fake note images.
Two output heads: authenticity (real/fake) and denomination (7-way).

**Inspection guide** (`src/currency_layouts.py`)
RBI-documented security feature locations (security thread, microprint
zone, serial number panels, identification mark) rendered as an overlay
on the uploaded image, plus a flag for which features are UV-reactive.
This is a reference aid for manual verification, not a model prediction —
see the "Honest scope note" below.

## Setup

```bash
pip install -r requirements.txt
```

## 1. Get data

Download one of:
- Kaggle: search "indian currency note images dataset"
- Mendeley: "Indian Currency Notes Dataset"

Place files under:
```
data/raw/real/<denomination>/*.jpg
data/raw/fake/<denomination>/*.jpg
```
e.g. `data/raw/real/500/note001.jpg`, `data/raw/fake/2000/note017.jpg`

If your dataset isn't split by denomination, set `DENOMINATION_AWARE = False`
in `src/data_prep.py` (and in the notebook) — it'll train a flat binary
classifier instead.

## 2. Calibrate region overlays (recommended before training)

```bash
python src/currency_layouts.py path/to/real_note.jpg 500
```
This saves `region_check_500.png` with boxes drawn over the security
thread / microprint / serial number zones. The ratios in
`DENOM_LAYOUTS` are derived from RBI's published feature descriptions,
not pixel-measured scans — visually check the boxes land correctly and
adjust the ratios if your dataset's images are cropped/oriented
differently.

## 3. Train (on Google Colab — needs GPU)

Upload `notebooks/train_stage1.ipynb` to Colab, mount your Drive with the
data under `MyDrive/ps6-counterfeit/data/raw/...`, run all cells.
Training ~15 epochs on a T4 GPU takes well under an hour for datasets in
the 3k-17k image range reported in the literature.

Download the resulting `stage1_best.pt` and place it at `models/stage1_best.pt`.

## 4. Run the demo

```bash
cd src
streamlit run app.py
```

## Honest scope note

This tool does **not** perform true UV-light feature detection — that
requires images captured under UV light, and no public dataset contains
genuine UV captures of Indian currency. The UV-reactive zones shown in
the app are a documented reference (where to check with an actual UV
lamp), not a model output. Be upfront about this distinction when
presenting to judges; framing it honestly reads as more credible than
implying the model "sees" UV features from a normal photo.

## Metrics that matter for judging

Per the evaluation focus in the problem statement ("counterfeit
detection accuracy across denominations and print quality"), report:
- Overall accuracy
- **Precision/recall on the fake class specifically** (more important
  than overall accuracy — a missed counterfeit is costlier than a false
  alarm)
- False negative count (counterfeits the model missed) — this is the
  number to minimize and the one to lead with in your presentation
- Per-denomination breakdown if your dataset supports it
