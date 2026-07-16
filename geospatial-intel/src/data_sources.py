"""
Data loaders for the Geospatial Crime Pattern Intelligence component.

Your actual files (place in geospatial-intel/data/raw/):
    NCRB_Table_1A_1.csv         - State/UT-wise IPC cognizable crimes 2020-2022
    INDIA_DISTRICTS.geojson     - 820 district boundary polygons
    INDIA_POLICE_STATIONS.geojson - 16,459 police station locations with lat/lon

The XLSX files (TABLE1A12, TABLE1A22, TABLE1A31, TABLE1A41, TABLE1B17) are
supplementary NCRB tables with richer crime category breakdowns. They are NOT
required for the core demo — the CSV alone is enough. Loaders for the XLSX
files are included below as optional enrichment if you want them later.
"""

import json
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data" 

# ── State name mapping: NCRB Title Case → GeoJSON UPPERCASE ──────────────────
# 35/36 states match automatically via .upper(); only this one needs a manual fix
STATE_NAME_MAP = {
    "Dadra and Nagar Haveli and Daman and Diu": "DADRA & NAGAR HAVELI & DAMAN & DIU",
}


def load_ncrb_csv(path: Path = None) -> pd.DataFrame:
    """
    Load NCRB_Table_1A_1.csv — state/UT-wise IPC cognizable crimes 2020-2022.

    Returns a clean DataFrame with columns:
        state_ncrb   : original name from CSV (Title Case)
        state_geo    : mapped name matching GeoJSON UPPERCASE keys
        crimes_2020  : IPC cognizable crimes 2020
        crimes_2021  : IPC cognizable crimes 2021
        crimes_2022  : IPC cognizable crimes 2022 (primary column used for risk scoring)
        crime_rate   : Rate of Cognizable Crimes (IPC) per lakh population, 2022
    """
    path = path or (DATA_DIR / "NCRB_Table_1A_1.csv")
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Place NCRB_Table_1A_1.csv in data/raw/")

    df = pd.read_csv(path)

    # Drop sub-total / grand-total rows
    df = df[~df["State/UT"].str.contains("Total", na=False)].copy()

    df = df.rename(columns={
        "State/UT":                                     "state_ncrb",
        "2020":                                         "crimes_2020",
        "2021":                                         "crimes_2021",
        "2022":                                         "crimes_2022",
        "Rate of Cognizable Crimes (IPC) (2022)":       "crime_rate",
    })

    for col in ["crimes_2020", "crimes_2021", "crimes_2022", "crime_rate"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    # Build the GeoJSON-compatible state name
    df["state_geo"] = df["state_ncrb"].apply(
        lambda s: STATE_NAME_MAP.get(s, s.upper())
    )

    keep = [c for c in ["state_ncrb", "state_geo", "crimes_2020",
                         "crimes_2021", "crimes_2022", "crime_rate"] if c in df.columns]
    return df[keep].reset_index(drop=True)


def load_districts_geojson(path: Path = None) -> dict:
    """
    Load INDIA_DISTRICTS.geojson (820 district boundary polygons).

    Key properties per feature:
        district  : district name (UPPERCASE, e.g. 'BENGALURU URBAN')
        state     : state name   (UPPERCASE, e.g. 'KARNATAKA')
        dist_code : district code
        st_code   : state code
    """
    path = path or (DATA_DIR / "INDIA_DISTRICTS.geojson")
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Place INDIA_DISTRICTS.geojson in data/raw/")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_police_stations(path: Path = None) -> pd.DataFrame:
    """
    Load INDIA_POLICE_STATIONS.geojson (16,459 stations with lat/lon).

    Returns DataFrame with columns:
        state, district, ps_name, lat, lon
    """
    path = path or (DATA_DIR / "INDIA_POLICE_STATIONS.geojson")
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Place INDIA_POLICE_STATIONS.geojson in data/raw/")
    with open(path, encoding="utf-8") as f:
        gj = json.load(f)

    rows = []
    for ft in gj["features"]:
        p = ft["properties"]
        if p.get("latitude") and p.get("longitude"):
            rows.append({
                "state":    p["state"],
                "district": p["district"],
                "ps_name":  p["ps"],
                "lat":      float(p["latitude"]),
                "lon":      float(p["longitude"]),
            })
    return pd.DataFrame(rows)


def load_ncrb_xlsx_table(filename: str, path: Path = None) -> pd.DataFrame:
    """
    Optional loader for the supplementary NCRB XLSX tables:
        TABLE1A12.xlsx  - IPC/BNS crimes state-wise 2022-2024
        TABLE1A22.xlsx  - SLL crimes state-wise 2022-2024
        TABLE1A31.xlsx  - Total IPC+SLL crimes 2022-2024
        TABLE1A41.xlsx  - Crime head-wise breakdown (78 categories x states)
        TABLE1B17.xlsx  - Metropolitan cities crime data

    These have complex multi-row headers. This loader returns the raw
    DataFrame; you'll need to inspect and slice appropriately per table.
    Not required for the core demo — the CSV is sufficient.
    """
    path = path or (DATA_DIR / filename)
    if not path.exists():
        raise FileNotFoundError(f"{path} not found.")
    return pd.read_excel(path, header=None)


if __name__ == "__main__":
    print("Checking data files...\n")
    checks = [
        ("NCRB CSV",          DATA_DIR / "NCRB_Table_1A_1.csv"),
        ("District GeoJSON",  DATA_DIR / "INDIA_DISTRICTS.geojson"),
        ("Police stations",   DATA_DIR / "INDIA_POLICE_STATIONS.geojson"),
    ]
    for name, path in checks:
        status = "FOUND" if path.exists() else "MISSING"
        print(f"  [{status}]  {name}: {path}")

    # Quick load test if files are present
    if (DATA_DIR / "NCRB_Table_1A_1.csv").exists():
        df = load_ncrb_csv()
        print(f"\nNCRB CSV loaded: {len(df)} states/UTs, "
              f"total 2022 crimes: {int(df['crimes_2022'].sum()):,}")
        print(df[["state_ncrb", "crimes_2022"]].head(5).to_string(index=False))
