import os
import sqlite3
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from backend.db import CSV_PATH as SHARED_CSV_PATH
from backend.db import DB_PATH as SHARED_DB_PATH
from backend.landscape import landscape_counts
from components.flyway_map import render_flyway_map
from components.monarch_banner import render_monarch_flight_banner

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


DOMESTIC_CSV = BASE_DIR / SHARED_CSV_PATH
MEXICO_CSV = BASE_DIR / "monarch_tables/Monarch_Watch_Tag_Recoveries_Central_Mexico.csv"

MEXICO_LANDSCAPE_TYPES = (
    "High-elevation fir and pine forests",
    "Rugged forested mountains and ridges",
    "Volcanic foothills",
    "Stream-fed hillsides and ravines",
    "Mountain valleys and basins",
    "Geothermal volcanic highlands",
    "Highland plains and broad valleys",
)


def render_landscape_chart(*, central_mexico: bool) -> None:
    st.subheader("Central Mexico Landscapes" if central_mexico else "Domestic Landscapes")
    try:
        counts = landscape_counts(MEXICO_CSV if central_mexico else DOMESTIC_CSV, central_mexico=central_mexico)
    except (OSError, ValueError) as exc:
        st.warning(f"Could not load landscape recoveries. {exc}")
        return

    if not counts:
        st.info("No recovery reports for the 2017–2025 seasons.")
        return

    chart_data = pd.DataFrame(counts)
    if central_mexico:
        seasons = chart_data["Season"].unique()
        categories = list(dict.fromkeys([*MEXICO_LANDSCAPE_TYPES, *chart_data["Landscape context"]]))
        index = pd.MultiIndex.from_product([seasons, categories], names=["Season", "Landscape context"])
        chart_data = chart_data.set_index(index.names).reindex(index, fill_value=0).reset_index()

    st.bar_chart(
        chart_data,
        x="Season",
        y="Recovery reports",
        color="Landscape context",
        stack=True,
        height=280,
    )
    if central_mexico:
        st.image(
            BASE_DIR / "assets/central_mexico_ecoregion_map.png",
            caption="CEC Level I reference map for Mexico.",
            width="stretch",
        )
        st.caption(
            "Landscape references: [Monarch reserve management plan](https://sidof.segob.gob.mx/notas/docFuente/767809), "
            "[CONABIO Valle de Bravo study](https://biodiversidad.gob.mx/monitoreo/m_ecosistemas/ValleBravo), "
            "and [Toluca hazard atlas](https://www2.toluca.gob.mx/wp-content/uploads/2024/10/15106_Toluca_Atlas_Interactivo_2024_COMPRIMIDO.pdf#page=46)."
        )
    else:
        st.caption(
            "City, state or province, and country locate each domestic report in a broad ecoregion. "
            "The region describes the landscape around the city. Uncertain matches are unclassified. "
            "[GeoNames](https://www.geonames.org/)"
        )
    st.caption(
        "Pasos, M. (2025, September 26). *Terrestrial ecoregions: Level I*. "
        "Commission for Environmental Cooperation. "
        "<https://www.cec.org/north-american-environmental-atlas/terrestrial-ecoregions-level-i/>"
    )


def render_stats_page() -> None:
    render_stats_content()
    st.divider()
    render_flyway_map()


def render_stats_content() -> None:
    render_monarch_flight_banner()
    st.title("Stats and Charts")
    st.caption("Team: Christina Rivera, Julian Gutierrez, Yahir Ortiz")

    st.markdown(
        "**Purpose**  \n"
        "Advanced Question Q1: Study the relationship between migration pattern "
        "and geo-info, weather, and landscape data."
    )

    st.markdown("### Landscape & Habitat")
    render_landscape_chart(central_mexico=False)
    render_landscape_chart(central_mexico=True)
    st.divider()

    # 2. The rest of the database metrics, charts, and tables below
    db_path = str(resolve_db_path())
    if not os.path.exists(db_path):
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

    m1, m2, m3 = st.columns(3)
    m1.metric("Total Recoveries in DB", len(db_df))
    m2.metric("Cached Weather Rows", len(weather_df))
    m3.metric("Unique Locations", db_df["location_name"].nunique())

    c1, c2 = st.columns(2)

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

    st.divider()
    st.subheader("Domestic Landscapes")
    try:
        domestic_landscapes = pd.read_csv(DOMESTIC_CSV.with_name("domestic_city_ecoregions.csv"))
    except (OSError, ValueError) as exc:
        st.warning(f"Could not load domestic landscapes. {exc}")
    else:
        st.dataframe(domestic_landscapes, width="stretch", hide_index=True)

    st.divider()
    st.subheader("Central Mexico Landscape Data")
    try:
        mexico_landscapes = pd.read_csv(MEXICO_CSV.with_name("central_mexico_site_ecoregions.csv"))
    except (OSError, ValueError) as exc:
        st.warning(f"Could not load Central Mexico landscapes. {exc}")
    else:
        st.dataframe(mexico_landscapes, width="stretch", hide_index=True)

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