"""
Hotspot detection and district risk scoring for patrol prioritisation.

Two complementary techniques:

1. State-level risk score — composite of complaint volume (70%) and crime
   rate per lakh population (30%), both min-max normalised across all 36
   states/UTs. Drives the priority ranking table in the dashboard.

2. DBSCAN spatial clustering — finds dense point clusters across state
   boundaries. Useful for detecting corridor-level patterns (e.g. a
   crime cluster spanning UP-Bihar border) that state-aggregate data misses.

Data source: NCRB_Table_1A_1.csv (state/UT-wise IPC cognizable crimes 2022)
"""

import pandas as pd
import numpy as np

try:
    from sklearn.cluster import DBSCAN
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False


def compute_state_risk_scores(
    ncrb_df: pd.DataFrame,
    volume_col: str = "crimes_2022",
    rate_col:   str = "crime_rate",
    volume_weight: float = 0.7,
    rate_weight:   float = 0.3,
) -> pd.DataFrame:
    """
    Computes a composite 0-100 risk score per state/UT.

    Formula:
        risk_score = (volume_weight × vol_normalised
                      + rate_weight  × rate_normalised) × 100

    Both components are min-max normalised across all states so the score
    is a RELATIVE ranking, not an absolute rate. This means:
      - Delhi (highest volume relative to small area) tends to score high
      - Large low-density states (Rajasthan) score moderate even with
        moderate absolute numbers
    For a per-capita absolute rate, you'd need population data to divide by.
    That's a good "future work" line in your presentation.

    Args:
        ncrb_df:        output of data_sources.load_ncrb_csv()
        volume_col:     column for complaint count (default: crimes_2022)
        rate_col:       column for crime rate per lakh (default: crime_rate)
        volume_weight:  weight for volume component (default 0.7)
        rate_weight:    weight for rate component (default 0.3)

    Returns:
        DataFrame sorted by risk_score descending, with added columns:
            risk_score, priority_rank, vol_norm, rate_norm
    """
    df = ncrb_df.copy()

    def _minmax(series: pd.Series) -> pd.Series:
        lo, hi = series.min(), series.max()
        if hi == lo:
            return pd.Series(0.5, index=series.index)
        return (series - lo) / (hi - lo)

    vol  = pd.to_numeric(df[volume_col], errors="coerce").fillna(0)
    rate = pd.to_numeric(df[rate_col],   errors="coerce").fillna(0)

    df["vol_norm"]   = _minmax(vol)
    df["rate_norm"]  = _minmax(rate)
    df["risk_score"] = ((volume_weight * df["vol_norm"]
                         + rate_weight  * df["rate_norm"]) * 100).round(1)

    df = df.sort_values("risk_score", ascending=False).reset_index(drop=True)
    df["priority_rank"] = df.index + 1

    return df


def detect_spatial_hotspots(
    points_df: pd.DataFrame,
    lat_col:     str   = "lat",
    lon_col:     str   = "lon",
    eps_km:      float = 50.0,
    min_samples: int   = 8,
) -> pd.DataFrame:
    """
    DBSCAN spatial clustering on lat/lon point data.
    Finds dense clusters that cross state-aggregate granularity.

    Args:
        points_df:   DataFrame with lat/lon columns (output of generate_synthetic_points)
        eps_km:      cluster radius in km (50km default — district-scale)
        min_samples: minimum points to form a cluster core

    Returns:
        Input DataFrame with added 'cluster_id' column.
        cluster_id == -1  means the point is noise (not part of any cluster).

    Note: eps_km is converted to degrees using 1° ≈ 111km. This is a rough
    approximation — fine for India-scale clustering at district level.
    """
    if not HAS_SKLEARN:
        raise ImportError("pip install scikit-learn  — required for DBSCAN clustering")

    if len(points_df) == 0:
        return points_df.assign(cluster_id=[])

    eps_deg = eps_km / 111.0
    coords  = points_df[[lat_col, lon_col]].values
    labels  = DBSCAN(eps=eps_deg, min_samples=min_samples).fit_predict(coords)

    result = points_df.copy()
    result["cluster_id"] = labels

    n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
    n_noise    = int((labels == -1).sum())
    print(f"DBSCAN: {n_clusters} clusters found, "
          f"{n_noise} isolated points (out of {len(points_df)} total)")
    return result


def summarise_hotspots(clustered_df: pd.DataFrame,
                       lat_col: str = "lat",
                       lon_col: str = "lon") -> pd.DataFrame:
    """
    Returns one summary row per cluster:
        cluster_id, center_lat, center_lon, point_count, states_in_cluster,
        dominant_type (crime_complaint vs counterfeit_seizure)
    """
    clusters = clustered_df[clustered_df["cluster_id"] != -1]
    if len(clusters) == 0:
        return pd.DataFrame(columns=["cluster_id", "center_lat",
                                     "center_lon", "point_count"])

    grp = clusters.groupby("cluster_id")

    summary = grp.agg(
        center_lat     = (lat_col, "mean"),
        center_lon     = (lon_col, "mean"),
        point_count    = (lat_col, "size"),
    ).reset_index()

    if "state" in clusters.columns:
        states = grp["state"].agg(lambda x: ", ".join(sorted(x.unique())))
        summary = summary.merge(states.rename("states"), on="cluster_id")

    if "point_type" in clusters.columns:
        dominant = grp["point_type"].agg(lambda x: x.value_counts().index[0])
        summary  = summary.merge(dominant.rename("dominant_type"), on="cluster_id")

    return summary.sort_values("point_count", ascending=False).reset_index(drop=True)


def top_enforcement_priorities(
    risk_df:   pd.DataFrame,
    top_n:     int = 5,
    state_col: str = "state_ncrb",
) -> list[dict]:
    """
    Returns a list of enforcement priority recommendations based on risk ranking.
    Each dict has: rank, state, risk_score, crimes_2022, recommendation
    """
    priorities = []
    for _, row in risk_df.head(top_n).iterrows():
        score = row["risk_score"]
        if score >= 75:
            action = "Immediate enhanced patrol + inter-district intelligence sharing"
        elif score >= 50:
            action = "Increased monitoring + coordination with state cyber cell"
        else:
            action = "Routine patrol with periodic cyber crime awareness drives"

        priorities.append({
            "rank":        int(row["priority_rank"]),
            "state":       row[state_col],
            "risk_score":  score,
            "crimes_2022": int(row["crimes_2022"]),
            "recommendation": action,
        })
    return priorities


if __name__ == "__main__":
    # Smoke test with synthetic data — no real files needed
    np.random.seed(0)

    sample_ncrb = pd.DataFrame({
        "state_ncrb":  ["Delhi", "Uttar Pradesh", "Maharashtra",
                         "Karnataka", "Tamil Nadu", "Rajasthan"],
        "state_geo":   ["DELHI", "UTTAR PRADESH", "MAHARASHTRA",
                         "KARNATAKA", "TAMIL NADU", "RAJASTHAN"],
        "crimes_2022": [300429, 401787, 374038, 158228, 181165, 120034],
        "crime_rate":  [1558.0,  165.4,  295.1,  233.5,  231.7,  148.2],
    })

    risk_df = compute_state_risk_scores(sample_ncrb)
    print("State risk scores:")
    print(risk_df[["priority_rank","state_ncrb","crimes_2022","risk_score"]].to_string(index=False))

    print("\nEnforcement priorities:")
    for p in top_enforcement_priorities(risk_df, top_n=3):
        print(f"  #{p['rank']} {p['state']} (score={p['risk_score']}) → {p['recommendation']}")

    # DBSCAN test
    pts = pd.DataFrame({
        "lat": np.random.normal(28.6, 0.3, 40).tolist() +  # Delhi cluster
               np.random.normal(19.1, 0.3, 25).tolist(),   # Mumbai cluster
        "lon": np.random.normal(77.2, 0.3, 40).tolist() +
               np.random.normal(72.9, 0.3, 25).tolist(),
        "state": ["Delhi"]*40 + ["Maharashtra"]*25,
        "point_type": ["crime_complaint"]*65,
    })
    clustered = detect_spatial_hotspots(pts, eps_km=50, min_samples=5)
    print("\nHotspot summary:")
    print(summarise_hotspots(clustered).to_string(index=False))
