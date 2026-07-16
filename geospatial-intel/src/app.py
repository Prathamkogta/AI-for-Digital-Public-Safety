"""
Geospatial Crime Pattern Intelligence — Command Centre Dashboard
Works directly with your actual uploaded files:
  - NCRB_Table_1A_1.csv
  - INDIA_DISTRICTS.geojson
  - INDIA_POLICE_STATIONS.geojson

Run: streamlit run app.py
Install: pip install streamlit folium streamlit-folium geopandas shapely pandas
"""

import json, random
import numpy as np
import pandas as pd
import folium
import streamlit as st
from folium.plugins import HeatMap, MarkerCluster
from streamlit_folium import st_folium
from pathlib import Path

st.set_page_config(page_title="Crime Pattern Command Centre", page_icon="🗺️", layout="wide")

# ── Paths: update these to match wherever you store the raw files ─────────────
BASE = Path(__file__).resolve().parent.parent / "data" 
NCRB_CSV          = BASE / "NCRB_Table_1A_1.csv"
DISTRICTS_GEOJSON = BASE / "INDIA_DISTRICTS.geojson"
POLICE_GEOJSON    = BASE / "INDIA_POLICE_STATIONS.geojson"

# ── State name mapping: NCRB Title Case → GeoJSON UPPERCASE ──────────────────
STATE_NAME_MAP = {
    "Dadra and Nagar Haveli and Daman and Diu": "DADRA & NAGAR HAVELI & DAMAN & DIU",
}

# State centroid (lat, lon) for scattering synthetic demo points
STATE_CENTROIDS = {
    "ANDHRA PRADESH":(15.9,79.7),"ARUNACHAL PRADESH":(28.2,94.7),"ASSAM":(26.2,92.9),
    "BIHAR":(25.1,85.3),"CHHATTISGARH":(21.3,81.7),"GOA":(15.3,74.0),
    "GUJARAT":(22.3,71.2),"HARYANA":(29.1,76.1),"HIMACHAL PRADESH":(31.1,77.2),
    "JHARKHAND":(23.6,85.3),"KARNATAKA":(15.3,75.7),"KERALA":(10.9,76.3),
    "MADHYA PRADESH":(22.9,78.7),"MAHARASHTRA":(19.7,75.7),"MANIPUR":(24.7,93.9),
    "MEGHALAYA":(25.5,91.4),"MIZORAM":(23.2,92.9),"NAGALAND":(26.2,94.6),
    "ODISHA":(20.9,84.4),"PUNJAB":(31.1,75.3),"RAJASTHAN":(27.0,74.2),
    "SIKKIM":(27.5,88.5),"TAMIL NADU":(11.1,78.7),"TELANGANA":(17.4,79.1),
    "TRIPURA":(23.7,91.7),"UTTAR PRADESH":(27.1,80.7),"UTTARAKHAND":(30.1,79.3),
    "WEST BENGAL":(22.9,87.9),"DELHI":(28.6,77.2),"CHANDIGARH":(30.7,76.8),
    "JAMMU AND KASHMIR":(33.7,75.3),"LADAKH":(34.2,77.6),
    "ANDAMAN AND NICOBAR ISLANDS":(11.7,92.7),"LAKSHADWEEP":(10.6,72.6),
    "PUDUCHERRY":(11.9,79.8),"DADRA & NAGAR HAVELI & DAMAN & DIU":(20.1,73.0),
}

random.seed(42); np.random.seed(42)

@st.cache_data
def load_ncrb():
    df = pd.read_csv(NCRB_CSV)
    df = df[~df["State/UT"].str.contains("Total", na=False)].copy()
    df = df.rename(columns={"State/UT": "state_ncrb", "2022": "crimes_2022"})
    df["crimes_2022"] = pd.to_numeric(df["crimes_2022"], errors="coerce").fillna(0)
    df["state_geo"] = df["state_ncrb"].apply(lambda s: STATE_NAME_MAP.get(s, s.upper()))
    rate_col = "Rate of Cognizable Crimes (IPC) (2022)"
    return df[["state_ncrb","state_geo","crimes_2022", rate_col]].reset_index(drop=True)

@st.cache_data
def load_districts():
    with open(DISTRICTS_GEOJSON) as f:
        return json.load(f)

@st.cache_data
def load_police():
    with open(POLICE_GEOJSON) as f:
        gj = json.load(f)
    return pd.DataFrame([{
        "state": ft["properties"]["state"], "district": ft["properties"]["district"],
        "ps_name": ft["properties"]["ps"],
        "lat": ft["properties"]["latitude"], "lon": ft["properties"]["longitude"],
    } for ft in gj["features"] if ft["properties"].get("latitude")])

@st.cache_data
def compute_risk(ncrb):
    df = ncrb.copy()
    rate_col = "Rate of Cognizable Crimes (IPC) (2022)"
    def mm(s):
        r = s.max()-s.min(); return (s-s.min())/r if r>0 else pd.Series(0.5,index=s.index)
    df["risk_score"] = (0.7*mm(df["crimes_2022"]) + 0.3*mm(pd.to_numeric(df[rate_col],errors="coerce").fillna(0)))*100
    df = df.sort_values("risk_score", ascending=False).reset_index(drop=True)
    df["priority_rank"] = df.index+1
    return df.round({"risk_score":1})

@st.cache_data
def gen_complaint_points(ncrb, ppm=0.008):
    rows = []
    for _, r in ncrb.iterrows():
        geo = r["state_geo"]
        if geo not in STATE_CENTROIDS: continue
        clat,clon = STATE_CENTROIDS[geo]
        for _ in range(max(1,int(r["crimes_2022"]*ppm))):
            rows.append({"lat":clat+np.random.normal(0,.8),"lon":clon+np.random.normal(0,.8),
                         "state":r["state_ncrb"],"point_type":"crime_complaint"})
    return pd.DataFrame(rows)

@st.cache_data
def gen_counterfeit_points(n=120):
    pool = (["MAHARASHTRA"]*18+["UTTAR PRADESH"]*16+["DELHI"]*14+["WEST BENGAL"]*12+
            ["KARNATAKA"]*10+["TAMIL NADU"]*10+["GUJARAT"]*8+["RAJASTHAN"]*7+["BIHAR"]*6+
            ["MADHYA PRADESH"]*5+["ANDHRA PRADESH"]*4+["TELANGANA"]*4+["KERALA"]*3+["PUNJAB"]*3)
    rows = []
    for _ in range(n):
        s = random.choice(pool)
        clat,clon = STATE_CENTROIDS.get(s,(22.,78.))
        rows.append({"lat":clat+np.random.normal(0,.5),"lon":clon+np.random.normal(0,.5),
                     "state":s.title(),"point_type":"counterfeit_seizure",
                     "denomination":random.choices(["500","100","200"],[7,2,1])[0]})
    return pd.DataFrame(rows)

def _clean_geojson(gj: dict) -> dict:
    """
    Cleans the GeoJSON before passing to folium choropleth:
      1. Replaces None state values (28 disputed-border features) with 'UNKNOWN'
         so folium does not raise ValueError on missing key_on values.
      2. Normalises 'GUJARAT and DNH & DD ISLANDS' -> 'GUJARAT'
         so it picks up the correct risk score from NCRB data.
    """
    cleaned = {"type": gj["type"], "features": []}
    for ft in gj["features"]:
        props = dict(ft["properties"])
        state = props.get("state")
        if state is None:
            props["state"] = "UNKNOWN"
        elif state == "GUJARAT and DNH & DD ISLANDS":
            props["state"] = "GUJARAT"
        cleaned["features"].append({
            "type": ft["type"], "properties": props, "geometry": ft["geometry"],
        })
    return cleaned


def build_map(risk_df, complaints, counterfeits, police,
              show_choro, show_heat, show_complaints, show_counterfeit,
              show_police, districts_gj):
    m = folium.Map(location=[22.5,79.0], zoom_start=5, tiles="CartoDB positron")

    if show_choro:
        clean_gj = _clean_geojson(districts_gj)
        folium.Choropleth(
            geo_data=clean_gj, data=risk_df,
            columns=["state_geo","risk_score"], key_on="feature.properties.state",
            fill_color="YlOrRd", fill_opacity=0.55, line_opacity=0.12,
            legend_name="State Risk Score (0–100)", nan_fill_color="#E8E8E8",
        ).add_to(m)

    if show_heat and len(complaints):
        HeatMap(complaints[["lat","lon"]].values.tolist(), radius=12, blur=18, min_opacity=0.3).add_to(m)

    if show_complaints and len(complaints):
        fg = folium.FeatureGroup(name="Crime complaints")
        for _,r in complaints.iterrows():
            folium.CircleMarker([r.lat,r.lon],radius=3,color="#2563EB",fill=True,
                fill_opacity=0.5,weight=0,popup=f"Crime complaint — {r.state}").add_to(fg)
        fg.add_to(m)

    if show_counterfeit and len(counterfeits):
        fg2 = folium.FeatureGroup(name="Counterfeit seizures")
        for _,r in counterfeits.iterrows():
            folium.CircleMarker([r.lat,r.lon],radius=5,color="#DC2626",fill=True,
                fill_opacity=0.85,weight=0,
                popup=f"Counterfeit — Rs {r.denomination} — {r.state}").add_to(fg2)
        fg2.add_to(m)

    if show_police and len(police):
        cluster = MarkerCluster(name="Police stations",show=False)
        for _,r in police.sample(min(2000,len(police)),random_state=1).iterrows():
            folium.Marker([r.lat,r.lon],
                popup=f"{r.ps_name} PS — {r.district}, {r.state}",
                icon=folium.Icon(color="blue",icon="shield",prefix="fa")).add_to(cluster)
        cluster.add_to(m)

    folium.LayerControl(collapsed=False).add_to(m)
    return m


def main():
    st.title("🗺️ Geospatial Crime Pattern Intelligence — Command Centre")
    st.caption("NCRB 2022 crime data · 820 district boundaries · 16,459 police stations · Synthetic point overlay")

    with st.spinner("Loading data..."):
        ncrb       = load_ncrb()
        districts  = load_districts()
        police     = load_police()
        risk_df    = compute_risk(ncrb)
        complaints = gen_complaint_points(ncrb)
        counterfeits = gen_counterfeit_points()

    col_map, col_panel = st.columns([2,1])

    with col_panel:
        st.subheader("Layers")
        show_choro       = st.checkbox("State risk choropleth",       value=True)
        show_heat        = st.checkbox("Crime density heatmap",       value=True)
        show_complaints  = st.checkbox("Crime complaint points",      value=False)
        show_counterfeit = st.checkbox("Counterfeit seizure points",  value=True)
        show_police      = st.checkbox("Police stations (clustered)", value=False)

        st.divider()
        st.subheader("Priority states")
        top_n = st.slider("Show top N", 5, 36, 10)
        disp = risk_df.head(top_n)[["priority_rank","state_ncrb","crimes_2022","risk_score"]]
        disp.columns = ["Rank","State/UT","2022 Crimes","Risk Score"]
        st.dataframe(disp, hide_index=True, use_container_width=True)

        top = risk_df.iloc[0]
        st.divider()
        st.warning(
            f"**Priority:** {top['state_ncrb']} — {int(top['crimes_2022']):,} crimes "
            f"(score {top['risk_score']}/100). Recommend enhanced patrol & intelligence sharing."
        )

    with col_map:
        m = build_map(risk_df, complaints, counterfeits, police,
                      show_choro, show_heat, show_complaints,
                      show_counterfeit, show_police, districts)
        st_folium(m, width=None, height=580, returned_objects=[])

    st.divider()
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("States/UTs", len(risk_df))
    c2.metric("Total 2022 crimes", f"{int(ncrb['crimes_2022'].sum()):,}")
    c3.metric("Police stations", f"{len(police):,}")
    c4.metric("Districts (boundary)", len(districts["features"]))

    with st.expander("Data transparency"):
        st.markdown("""
        **Crime data:** NCRB Table 1A.1 — IPC cognizable crimes 2022, state/UT-wise.
        **District boundaries:** INDIA_DISTRICTS.geojson (820 districts).
        **Police stations:** INDIA_POLICE_STATIONS.geojson (16,459 stations with lat/lon).
        **Complaint & seizure points:** Synthetic, proportional to real NCRB state-level volumes.
        Real point-level coordinates are not publicly released — density patterns are real, individual positions are illustrative.
        """)

    with st.sidebar:
        st.markdown("""
        ### Risk score formula
        `Score = 0.7 × vol_norm + 0.3 × rate_norm`

        Both normalised (min-max) across all 36 states/UTs, scaled 0–100.
        Volume: raw 2022 IPC complaints.
        Rate: cognizable crimes per lakh population.
        """)

if __name__ == "__main__":
    main()
