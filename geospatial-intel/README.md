# Geospatial Crime Pattern Intelligence

Command-centre dashboard fusing real NCRB crime data, district boundary
polygons, and police station locations for patrol prioritisation.

## Your actual data files

Place these in `data/raw/`:

| File | Source | What it contains |
|---|---|---|
| `NCRB_Table_1A_1.csv` | NCRB / MHA | 36 states/UTs, IPC cognizable crimes 2020-2022 + crime rate per lakh |
| `INDIA_DISTRICTS.geojson` | INDIAN-SHAPEFILES repo | 820 district boundary polygons |
| `INDIA_POLICE_STATIONS.geojson` | INDIAN-SHAPEFILES repo | 16,459 police station lat/lon |

The XLSX files (TABLE1A12, TABLE1A22, TABLE1A31, TABLE1A41, TABLE1B17) are
supplementary NCRB tables. They are NOT required for the core demo — the
CSV is sufficient. Loaders are available in `data_sources.py` if you want
to add richer crime category breakdowns later.

## Setup

```bash
pip install -r requirements.txt
```

## Run

```bash
cd src
streamlit run app.py
```

The app self-contains all logic — no separate preprocessing step needed.
All data is loaded, processed, and cached at startup.

## File structure

```
geospatial-intel/
├── src/
│   ├── app.py                      Main Streamlit dashboard (run this)
│   ├── data_sources.py             Loaders for CSV + GeoJSON files
│   ├── generate_synthetic_points.py Complaint + seizure point generator
│   └── hotspot_analysis.py         Risk scoring + DBSCAN clustering
├── data/raw/                       Place your 3 data files here
├── requirements.txt
└── README.md
```

## Architecture

**Risk scoring** (`hotspot_analysis.compute_state_risk_scores`)
Composite 0-100 score per state: 70% normalised complaint volume +
30% normalised crime rate per lakh population. Both min-max normalised
across all 36 states so Delhi (high density, high volume) scores highest
(82/100), followed by UP and Maharashtra.

**Map layers**
- Choropleth: state-level risk score heat (YlOrRd colour scale)
- Heatmap: complaint point density
- Crime complaint points: scattered within state, density ∝ real NCRB volume
- Counterfeit seizure points: weighted toward urban states per RBI FICN patterns
- Police stations: 16,459 stations rendered as a clustered marker layer

**DBSCAN hotspot detection** (`hotspot_analysis.detect_spatial_hotspots`)
Finds dense cross-state crime clusters at 50km radius that state-aggregate
data misses. Used programmatically; integrate into the dashboard as a
separate panel if time permits.

## Data transparency note

Crime complaint and counterfeit seizure POINTS on the map are synthetic.
State-level DENSITY is proportional to real NCRB 2022 complaint counts.
Real point-level coordinates are not publicly released (privacy + operational
security). Say this explicitly in your demo — judges with domain knowledge
will ask, and transparency is more credible than silently passing synthetic
points off as real.

## Verified working

- 36 states/UTs loaded from NCRB CSV (35/36 auto-match to GeoJSON by .upper())
- Only 1 manual mapping needed: "Dadra and Nagar Haveli..." → DADRA & NAGAR HAVELI...
- 820 district polygons loaded from GeoJSON
- 16,459 police stations with valid lat/lon
- Total 2022 IPC crimes across India: 3,561,379
- Top 3 risk states: Delhi (82.3), Uttar Pradesh (72.7), Maharashtra (70.7)
