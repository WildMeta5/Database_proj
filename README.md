# Monarch Migration Flyway & Weather Analytics (`Database_proj`)

An interactive geospatial and relational database application built for **CSCI-4333 (Database Design & Implementation)** to track Monarch butterfly tag recoveries across North American migration flyways and enrich recovery events with historical and current weather conditions.

---

## Features

- **Interactive Migration Flyway Map (`front.py`):**
  - Renders North American Monarch migration corridors (Great Lakes to Central Texas and Northeast/Mid-Atlantic routes) and color-coded tag recovery pings (`City`, `Rural`, `Unknown`) using **Streamlit** and **Folium**.
  - Supports filtering by recovery location type, adjusting maximum displayed pings, and clicking individual markers or flyway routes to inspect matching SQLite records.
- **SQLite-Backed Weather Caching (`backend/weather.py`):**
  - Queries **Open-Meteo** forecast and historical archive endpoints for daily temperature extremes, precipitation, and dominant wind speed (`mph`) and direction.
  - Persists results in a local `weather_history` SQLite table keyed by rounded coordinates `(lat_key, lon_key)` and observation date (`obs_date`) to eliminate redundant API calls.
- **Relational Recovery Storage (`backend/db.py` & `monarch_tables/`):**
  - Integrates Monarch Watch domestic and Central Mexico tag recovery datasets into a local SQLite database (`monarch_data.db` / `monarch.db`) with dynamic place-to-coordinate resolution from `ref_data/`.

---

## Tech Stack

- **Frontend:** Python, Streamlit, Folium (`streamlit-folium`)
- **Backend & Data Processing:** Python, SQLite3, Pandas, Requests
- **External APIs:** Open-Meteo Forecast & Historical Weather Archive APIs

---

## Project Structure

```text
Database_proj/
├── backend/
│   ├── db.py              # SQLite database and CSV dataset path configuration
│   └── weather.py         # Open-Meteo client and SQLite weather_history cache
├── monarch_tables/        # Source Monarch Watch tag recovery CSV datasets
├── front.py               # Main Streamlit UI and interactive Folium map
├── requirements.txt       # Python package dependencies
└── README.md
