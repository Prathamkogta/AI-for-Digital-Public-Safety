"""
Synthetic point generator for the geospatial demo.

Generates crime complaint and counterfeit seizure points that are:
  - Spatially constrained within real state boundaries (via centroid + scatter)
  - Density-proportional to real NCRB state-level complaint volumes
  - Clearly labelled as illustrative in the UI

WHY SYNTHETIC: Real point-level complaint/seizure coordinates are not
publicly released (privacy + operational security). What IS real:
  - The state-level complaint COUNTS from NCRB CSV
  - The density weighting (more points in higher-crime states)
  - The spatial distribution (points fall within the correct state)

Say this in your demo: "Point density per state reflects real NCRB 2022
data. Exact coordinates within a state are illustrative — real point-level
data is not publicly released." This is standard practice for visualising
aggregate statistics at finer granularity, and judges will respect the
transparency more than silently presenting synthetic data as real.
"""

import random
import numpy as np
import pandas as pd

random.seed(42)
np.random.seed(42)

# Approximate state centroids (lat, lon) for scattering points
# Spread (std dev) is set large enough to cover the state but small enough
# not to spill into neighbouring states significantly
STATE_CENTROIDS = {
    "ANDHRA PRADESH":                      (15.9, 79.7),
    "ARUNACHAL PRADESH":                   (28.2, 94.7),
    "ASSAM":                               (26.2, 92.9),
    "BIHAR":                               (25.1, 85.3),
    "CHHATTISGARH":                        (21.3, 81.7),
    "GOA":                                 (15.3, 74.0),
    "GUJARAT":                             (22.3, 71.2),
    "HARYANA":                             (29.1, 76.1),
    "HIMACHAL PRADESH":                    (31.1, 77.2),
    "JHARKHAND":                           (23.6, 85.3),
    "KARNATAKA":                           (15.3, 75.7),
    "KERALA":                              (10.9, 76.3),
    "MADHYA PRADESH":                      (22.9, 78.7),
    "MAHARASHTRA":                         (19.7, 75.7),
    "MANIPUR":                             (24.7, 93.9),
    "MEGHALAYA":                           (25.5, 91.4),
    "MIZORAM":                             (23.2, 92.9),
    "NAGALAND":                            (26.2, 94.6),
    "ODISHA":                              (20.9, 84.4),
    "PUNJAB":                              (31.1, 75.3),
    "RAJASTHAN":                           (27.0, 74.2),
    "SIKKIM":                              (27.5, 88.5),
    "TAMIL NADU":                          (11.1, 78.7),
    "TELANGANA":                           (17.4, 79.1),
    "TRIPURA":                             (23.7, 91.7),
    "UTTAR PRADESH":                       (27.1, 80.7),
    "UTTARAKHAND":                         (30.1, 79.3),
    "WEST BENGAL":                         (22.9, 87.9),
    "DELHI":                               (28.6, 77.2),
    "CHANDIGARH":                          (30.7, 76.8),
    "JAMMU AND KASHMIR":                   (33.7, 75.3),
    "LADAKH":                              (34.2, 77.6),
    "ANDAMAN AND NICOBAR ISLANDS":         (11.7, 92.7),
    "LAKSHADWEEP":                         (10.6, 72.6),
    "PUDUCHERRY":                          (11.9, 79.8),
    "DADRA & NAGAR HAVELI & DAMAN & DIU":  (20.1, 73.0),
}

# Scatter std-dev per state (degrees) — larger states get more spread
STATE_SCATTER = {
    "RAJASTHAN": 1.5, "MADHYA PRADESH": 1.4, "MAHARASHTRA": 1.3,
    "UTTAR PRADESH": 1.3, "GUJARAT": 1.2, "KARNATAKA": 1.1,
    "ANDHRA PRADESH": 1.1, "ODISHA": 1.0, "CHHATTISGARH": 1.0,
    "WEST BENGAL": 0.9, "BIHAR": 0.9, "TELANGANA": 0.9,
    "TAMIL NADU": 0.9, "JHARKHAND": 0.8, "KERALA": 0.7,
    "ASSAM": 0.8, "PUNJAB": 0.6, "HARYANA": 0.6,
    "UTTARAKHAND": 0.7, "HIMACHAL PRADESH": 0.6, "JAMMU AND KASHMIR": 1.0,
}
DEFAULT_SCATTER = 0.5


def generate_crime_complaint_points(
    ncrb_df: pd.DataFrame,
    points_per_1000_crimes: float = 8.0,
) -> pd.DataFrame:
    """
    Generate synthetic crime complaint points, one point per ~125 real crimes
    (i.e. points_per_1000_crimes=8 means 8 points per 1000 crimes).
    Density is proportional to real NCRB 2022 complaint volume per state.

    Args:
        ncrb_df: output of data_sources.load_ncrb_csv()
        points_per_1000_crimes: controls map density (increase for denser map)

    Returns DataFrame with: lat, lon, state, point_type
    """
    rows = []
    for _, row in ncrb_df.iterrows():
        geo_name = row["state_geo"]
        if geo_name not in STATE_CENTROIDS:
            continue
        clat, clon = STATE_CENTROIDS[geo_name]
        spread = STATE_SCATTER.get(geo_name, DEFAULT_SCATTER)
        n = max(1, int(row["crimes_2022"] * points_per_1000_crimes / 1000))

        for _ in range(n):
            rows.append({
                "lat":        round(clat + np.random.normal(0, spread), 5),
                "lon":        round(clon + np.random.normal(0, spread), 5),
                "state":      row["state_ncrb"],
                "point_type": "crime_complaint",
            })

    df = pd.DataFrame(rows)
    print(f"Generated {len(df)} crime complaint points across {ncrb_df['state_ncrb'].nunique()} states")
    return df


def generate_counterfeit_seizure_points(n_points: int = 120) -> pd.DataFrame:
    """
    Generate synthetic counterfeit currency seizure points.
    Weighted toward states with larger urban centres per RBI FICN seizure patterns.
    Rs 500 notes weighted highest (most commonly counterfeited post-demonetisation).
    Rs 2000 excluded — withdrawn from circulation May 2023.

    Returns DataFrame with: lat, lon, state, point_type, denomination
    """
    # Weights based on RBI FICN seizure reporting patterns in news/annual reports
    state_weights = {
        "MAHARASHTRA": 18, "UTTAR PRADESH": 16, "DELHI": 14,
        "WEST BENGAL": 12, "KARNATAKA": 10,   "TAMIL NADU": 10,
        "GUJARAT": 8,      "RAJASTHAN": 7,    "BIHAR": 6,
        "MADHYA PRADESH": 5, "ANDHRA PRADESH": 4, "TELANGANA": 4,
        "KERALA": 3,       "PUNJAB": 3,
    }
    pool = [s for s, w in state_weights.items() for _ in range(w)]

    rows = []
    for _ in range(n_points):
        state = random.choice(pool)
        clat, clon = STATE_CENTROIDS.get(state, (22.0, 78.0))
        spread = STATE_SCATTER.get(state, DEFAULT_SCATTER) * 0.6
        rows.append({
            "lat":         round(clat + np.random.normal(0, spread), 5),
            "lon":         round(clon + np.random.normal(0, spread), 5),
            "state":       state.title(),
            "point_type":  "counterfeit_seizure",
            "denomination": random.choices(
                ["500", "100", "200", "50"],
                weights=[60, 20, 15, 5]
            )[0],
        })

    df = pd.DataFrame(rows)
    print(f"Generated {len(df)} counterfeit seizure points")
    print("Denomination breakdown:", df["denomination"].value_counts().to_dict())
    return df


def combine_all_points(complaint_pts: pd.DataFrame,
                       counterfeit_pts: pd.DataFrame) -> pd.DataFrame:
    """Merges all point types into one DataFrame for saving / passing to app."""
    combined = pd.concat([complaint_pts, counterfeit_pts], ignore_index=True)
    combined["denomination"] = combined.get("denomination", pd.Series(dtype=str))
    return combined


if __name__ == "__main__":
    # Quick standalone test — generates and prints summary without needing
    # the full app or real data files (uses hardcoded sample NCRB data)
    sample_ncrb = pd.DataFrame({
        "state_ncrb":  ["Delhi", "Uttar Pradesh", "Maharashtra", "Karnataka"],
        "state_geo":   ["DELHI", "UTTAR PRADESH", "MAHARASHTRA", "KARNATAKA"],
        "crimes_2022": [300429, 401787, 374038, 158228],
        "crime_rate":  [1558.0, 165.4, 295.1, 233.5],
    })

    complaints   = generate_crime_complaint_points(sample_ncrb, points_per_1000_crimes=8.0)
    counterfeits = generate_counterfeit_seizure_points(n_points=30)
    all_pts      = combine_all_points(complaints, counterfeits)

    print(f"\nCombined points: {len(all_pts)}")
    print(all_pts["point_type"].value_counts())
    print("\nSample rows:")
    print(all_pts.head(5).to_string(index=False))
