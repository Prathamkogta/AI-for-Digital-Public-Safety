# PS6 — Digital Public Safety Intelligence Suite
> A unified command center and citizen protection platform integrating computer vision, NLP, and geospatial analytics.

---

## 📌 Project Overview
**Digital Public Safety Intelligence Suite (PS6)** is an AI-powered public safety platform developed for the **ET AI Hackathon 2026**. Designed to protect citizens and empower law enforcement agencies, the platform brings together three cutting-edge public safety solutions under a unified vision:

1. **Counterfeit Detector**: A computer vision system to classify denominations and audit physical security features of banknotes.
2. **Citizen Fraud Shield**: A conversational scam classifier leveraging multi-lingual NLP (with fallback support) to parse scam texts/audio and explain risks.
3. **Geospatial Intelligence Dashboard**: A command-center geospatial dashboard for law enforcement displaying risk heatmaps and hotspot clustering.

---

## 📊 System Architecture & Data Flow

Below is the complete system flow diagram. It shows how inputs flow through each component, the core ML models involved, the local database/fallback pipelines, and how the modules integrate into a unified Streamlit Command Center interface.

```mermaid
flowchart TD
    %% Define Styles
    classDef main fill:#1E293B,stroke:#38BDF8,stroke-width:2px,color:#F8FAFC
    classDef input fill:#334155,stroke:#94A3B8,stroke-width:1px,color:#F8FAFC
    classDef process fill:#0F172A,stroke:#10B981,stroke-width:2px,color:#F8FAFC
    classDef output fill:#0F172A,stroke:#F59E0B,stroke-width:2px,color:#F8FAFC

    subgraph UserInterface [Unified Streamlit Command Center UI]
        direction TB
        UI[Main App Navigation / Router]:::main
    end

    %% Counterfeit detector flow
    subgraph CounterfeitDetector [Counterfeit Note Detection System]
        direction TB
        CD_Input[Note Image Upload]:::input --> CD_Side[Side Classifier: Front / Back]:::process
        CD_Side --> CD_Denom[Denomination Classifier]:::process
        CD_Denom --> CD_YOLO[YOLOv8 Security Feature Detection]:::process
        CD_YOLO --> CD_Scorer[Security Verification Scorer]:::process
        CD_Scorer --> CD_Results[Authenticity Certificate & Report]:::output
    end

    %% Fraud Shield Flow
    subgraph FraudShield [Citizen Fraud Shield & Scam Guard]
        direction TB
        FS_Input[Scam Text Input or Speech Audio]:::input --> FS_Whisper[Whisper API: Audio-to-Text Transcription]:::process
        FS_Whisper & FS_Input --> FS_Classifier[MuRIL / Transformer Scam Classifier]:::process
        FS_Classifier --> FS_RuleBased[Rule-Based Fallback Engine]:::process
        FS_RuleBased --> FS_LLM[LLM Explainer: Reason & Safety Tips]:::process
        FS_LLM --> FS_Results[Scam Risk Level & Alerts]:::output
    end

    %% Geospatial Intel Flow
    subgraph GeospatialIntel [Command Centre Geospatial Dashboard]
        direction TB
        GI_Inputs[(NCRP Complaints, boundary GeoJSON, NCRB stats)]:::input --> GI_Hotspots[DBSCAN Density-Based Hotspot Clustering]:::process
        GI_Inputs --> GI_Scoring[Multi-factor District Risk Scoring Engine]:::process
        GI_Hotspots & GI_Scoring --> GI_Folium[Interactive Folium Maps]:::process
        GI_Folium --> GI_Dashboard[Live Geospatial Intel Dashboard]:::output
    end

    %% Connections for Unified App
    UI -.-> |Navigate| CounterfeitDetector
    UI -.-> |Navigate| FraudShield
    UI -.-> |Navigate| GeospatialIntel

    %% Data Integration Points
    CD_Results --> |Log Seizure Events| GI_Inputs
    FS_Results --> |Log Reported Scam Incidents| GI_Inputs
```

---

## 📂 Repository Structure

The suite is structured modularly. Each sub-project acts as a standalone unit with its own models, processing scripts, and interfaces:

```
ps6-public-safety/
├── counterfeit-detector/    # Computer vision: real/fake note classifier
│   ├── src/                 # model.py, data_prep.py, currency_layouts.py, inference.py, app.py
│   ├── notebooks/           # train_stage1.ipynb (run on Google Colab)
│   ├── data/, models/       # (gitignored — populate locally)
│   └── README.md
│
├── geospatial-intel/        # Command-centre dashboard: risk scoring + hotspots
│   ├── src/                 # data_sources.py, generate_synthetic_points.py, hotspot_analysis.py, app.py
│   ├── data/, models/       # District boundary GeoJSON and NCRB statistics
│   └── README.md
│
├── fraud-shield/            # Conversational scam classifier (multilingual NLP)
│   ├── src/                 # scam_corpus.py, inference.py, rule_based_fallback.py, app.py
│   ├── notebooks/           # train_scam_classifier.ipynb (run on Google Colab)
│   ├── data/, models/       # Dataset files and scam classification weights (gitignored)
│   └── README.md
│
├── shared/                  # Common utility modules for cross-module integration
│
└── requirements.txt         # Unified requirements file for the complete workspace
```

---

## 🚀 Quick Start Guide

### Setup Virtual Environment
We recommend setting up a Python virtual environment to isolate dependencies:

```bash
# Clone the repository
git clone <your-repository-url>
cd ps6-public-safety

# Create and activate virtual environment
python -m venv .venv

# On Windows (PowerShell):
.venv\Scripts\Activate.ps1

# On macOS/Linux:
source .venv/bin/activate
```

### Install Dependencies
To install all requirements for all 3 components at once, run:
```bash
pip install -r requirements.txt
```

### Running Individual Apps

Each module is run independently using Streamlit:

1. **Counterfeit Detector**:
   ```bash
   cd counterfeit-detector/src
   streamlit run app.py
   ```
2. **Geospatial Intelligence Dashboard**:
   ```bash
   cd geospatial-intel/src
   streamlit run app.py
   ```
3. **Citizen Fraud Shield**:
   ```bash
   cd fraud-shield/src
   streamlit run app.py
   ```

---

## ⚙️ Component Details & Model Architecture

### 1. Counterfeit Detector
* **Overview**: Validates the authenticity of Indian Rupees (specifically ₹500 notes).
* **Stack**: PyTorch, YOLOv8, Pillow, Streamlit.
* **Architecture**:
  * **Side Classifier**: Determines if the note image is the front (obverse) or back (reverse) side.
  * **Denomination Classifier**: Confirms the denomination value.
  * **YOLOv8 Feature Detector**: Localizes critical security components (e.g., Mahatma Gandhi portrait, security thread, Ashoka Pillar, microprinting, latent image).
  * **Rule-based Security Scorer**: Validates that all detected security features fall within standard geometrical and spatial layouts defined by the RBI.

### 2. Citizen Fraud Shield
* **Overview**: Classifies potential phishing, lottery, and employment scams from multilingual voice or text inputs.
* **Stack**: Hugging Face Transformers (`MuRIL`), Whisper (Speech-to-Text), Streamlit.
* **Architecture**:
  * **Speech Audio Transcriber**: Uses OpenAI's Whisper model to transcribe audio complaints into text.
  * **Classifier Model**: Fine-tuned Multilingual Representations for Indian Languages (`MuRIL`) to capture scam signals in English, Hindi, and Hinglish.
  * **Rule-based Fallback**: A keyword-based classifier that handles inputs when GPU/PyTorch/Transformers environments are unavailable, guaranteeing high availability.
  * **LLM Explainer**: Automatically generates comprehensive safety checklists and explanations for citizens describing why the input is categorized as a scam.

### 3. Geospatial Intelligence
* **Overview**: Aggregates national crime datasets (NCRB Table 1A) and coordinates to cluster hotspots and calculate real-time crime risk ratings for districts.
* **Stack**: Folium, DBSCAN (Scikit-Learn), Streamlit-Folium, Pandas.
* **Architecture**:
  * **Hotspot Analyzer**: Uses density-based clustering (`DBSCAN`) to automatically identify crime clusters without requiring pre-defined hotspot counts.
  * **Risk Scoring Engine**: Leverages historic crime reports, demographic parameters, and simulated counterfeit/scam reports to score districts on a risk index.
  * **Interactive Folium Map**: Renders layered marker clusters, choropleth maps, and heatmaps showing critical areas.

---

## 🛠️ Verification & Sandbox Execution Details

Tested and confirmed working in this workspace:
- **Geospatial risk scoring + DBSCAN clustering** (`hotspot_analysis.py`) and Folium map rendering.
- **Scam text keyword fallback logic** and corpus generator (`scam_corpus.py`).
- **Counterfeit detector alignment overlays** and security feature parsing structures (`currency_layouts.py`).

### Verification Pending Local Resources (GPU/Data Access):
* **Training End-to-End**: Actual model fine-tuning loops for `MuRIL` and YOLOv8 require local dataset population (Kaggle/Mendeley Rupee dataset) and GPU availability.
* **Region Calibration**: The coordinates mapping security feature zones in `currency_layouts.py` must be calibrated using high-resolution flatbed note scans prior to deployment.

---

## 🤝 Project Integration (Future Phase)
When merging the suite into a single user interface:
1. **Seamless Routing**: Use a Streamlit multi-page setup (`st.navigation` or a `pages/` directory layout) to compile the 3 standalone apps.
2. **Real-time Seizure Feeds**: Direct outputs from the counterfeit detector scans to log location-based note seizures directly onto the Geospatial Intelligence dashboard.
3. **Scam Alert Feeds**: Feed citizen scam classifications from the Fraud Shield app into the Command Center Geospatial map to visualize phishing campaigns in real-time.

---
*Created as part of the ET AI Hackathon 2026. Designed to bring intelligence and security to public safety systems.*
