import os
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

try:
    from backend.db import CSV_PATH as SHARED_CSV_PATH
    from backend.db import DB_PATH as SHARED_DB_PATH
except ImportError:
    SHARED_DB_PATH = Path("monarch_data.db")
    SHARED_CSV_PATH = Path("monarch_tables/Monarch_Watch_Domestic_Tag_Recoveries_Seasons_2017_2025.csv")

try:
    from backend.weather import resolve_db_path
except ImportError:
    def resolve_db_path(db_path=None) -> Path:
        if db_path is not None:
            return Path(db_path)
        for candidate in (Path(SHARED_DB_PATH), Path("monarch.db")):
            if candidate.exists():
                return candidate
        return Path(SHARED_DB_PATH)


FILE_1 = str(SHARED_CSV_PATH)
FILE_2 = str(Path("monarch_tables/Monarch_Watch_Central_Mexico_Tag_Recoveries.csv"))


def render_stats_page() -> None:
    st.title("📊 Advance Q1 Stats: Weather, Cities/Rural & Landscape")
    st.caption("Team: Christina Rivera, Julian Gutierrez, Yahir Ortiz")

    db_path = str(resolve_db_path())
    if not os.path.exists(db_path):
        st.warning(f"Database `{db_path}` not found. Build it from the main map page first.")
        return

    conn = sqlite3.connect(db_path)
    try:
        tables = {
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        db_df = (
            pd.read_sql_query(
                "SELECT tag_code, recovery_date, location_name, source, location_type FROM recoveries",
                conn,
            )
            if "recoveries" in tables
            else pd.DataFrame()
        )
        weather_df = (
            pd.read_sql_query("SELECT * FROM weather_history", conn)
            if "weather_history" in tables
            else pd.DataFrame()
        )
    finally:
        conn.close()

    if db_df.empty:
        st.warning("No `recoveries` records found in the database yet.")
        return

    raw_dom = pd.read_csv(FILE_1, low_memory=False) if os.path.exists(FILE_1) else pd.DataFrame()
    raw_mex = pd.read_csv(FILE_2, low_memory=False) if os.path.exists(FILE_2) else pd.DataFrame()

    m1, m2, m3 = st.columns(3)
    m1.metric("Total Recoveries in DB", len(db_df))
    m2.metric("Cached Weather Rows", len(weather_df))
    m3.metric("Unique Locations", db_df["location_name"].nunique())

    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown("### 1. Weather & Seasonal Pattern")
        dated = db_df[db_df["recovery_date"].notna() & (db_df["recovery_date"] != "Unknown")].copy()
        if not dated.empty:
            dated["month"] = (
                pd.to_datetime(dated["recovery_date"], errors="coerce")
                .dt.to_period("M")
                .astype(str)
            )
            dated = dated[dated["month"] != "NaT"]
            if not dated.empty:
                st.line_chart(dated.groupby("month").size().sort_index(), height=280)
            else:
                st.info("No parseable recovery dates available.")
        else:
            st.info("No recovery dates available.")

    with c2:
        st.markdown("### 2. Cities / Rural Geo-Info")
        st.bar_chart(
            db_df["location_type"]
            .fillna("Unknown")
            .value_counts()
            .reindex(["City", "Rural", "Unknown"], fill_value=0),
            height=280,
        )

    with c3:
        st.markdown("### 3. Landscape & Habitat")
        patterns = {
            "Forest / Oyamel": r"\b(forest|oyamel|pine|woods|canopy|trees?)\b",
            "Meadow / Field": r"\b(field|meadow|prairie|grass|garden|yard)\b",
            "Sanctuary / Park": r"\b(sanctuary|refuge|park|reserve|ejido|nwr)\b",
            "Water / Coast": r"\b(coast|beach|river|creek|lake|marsh|wetland)\b",
        }
        pool = pd.Series(dtype=str)
        for df_src, cols in [
            (raw_dom, ["City/Location", "State/Prov", "Notes"]),
            (raw_mex, ["Location", "State", "Notes"]),
        ]:
            present = [c for c in cols if c in df_src.columns]
            if present:
                pool = pd.concat([pool, df_src[present].fillna("").agg(" ".join, axis=1)], ignore_index=True)

        if not pool.empty:
            counts = pd.Series({
                k: int(pool.str.contains(v, case=False, regex=True, na=False).sum())
                for k, v in patterns.items()
            })
            st.bar_chart(counts, height=280)
        else:
            st.info("No source CSVs available for landscape matching.")

    if not weather_df.empty:
        st.divider()
        st.subheader("Cached Travel Weather History (`weather_history`)")
        st.dataframe(weather_df, width="stretch")

    st.divider()
    st.subheader("Tag Recoveries Preview")
    st.dataframe(db_df.head(300), width="stretch")


if __name__ == "__main__":
    st.set_page_config(page_title="Advance Q1 Stats & Charts", page_icon="📊", layout="wide")
    render_stats_page()