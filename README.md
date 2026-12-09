# Monarch Migration Flyway & Weather Analytics (`Database_proj`)

An interactive geospatial and relational database application built for **CSCI-4333 (Database Design & Implementation)** to track Monarch butterfly tag recoveries across North American migration flyways and enrich recovery events with historical and current weather conditions.

---
## To Run locally..
Make sure to that you install the required packages using:
```sh
pip install -r requirements.txt
```
or
```sh
python -m pip install -r requirements.txt
```
Depending on your set up.
Then you can run:

```sh
python -m streamlit run pages/Stats_and_Charts.py
```
Once your done do CTRL + C on the terminal to stop.

## Features

- **Interactive Migration Flyway Map (`components/flyway_map.py`):**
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
├── components/            # Butterfly banner and interactive map
├── pages/Stats_and_Charts.py # Streamlit entry point
├── requirements.txt       # Python package dependencies
└── README.md
```

## Landscape chart

Domestic reports use the recovery city, state or province, and country. The
app reads the precomputed `monarch_tables/domestic_city_ecoregions.csv` lookup
locally. To build it, populated-place names and aliases from GeoNames were
matched within the recorded administrative area, then their coordinates were
overlaid on the CEC Level I ecoregion boundaries. A location is classified when
the candidate locations agree on one ecoregion. Unresolved reports remain in
the chart as **Ecoregion unclassified**. These are regional landscapes around
cities. Central Mexico groups recovery locations into seven local landscape
types based on their surrounding terrain and vegetation. The
`monarch_tables/central_mexico_site_ecoregions.csv` lookup lists all 18 locations,
their landscape type, and the basis for identifying the location. Assignments
for Las Palmas, San Andrés, Ixtlahuaca, and Cañada del Salto are tentative.
The CEC Level I map is displayed beneath the Central Mexico chart for regional
context.

- City data from [GeoNames](https://www.geonames.org/), CC BY 4.0.
- Ecoregions from the Commission for Environmental Cooperation (2021),
  [North American Environmental Atlas, Terrestrial Ecoregions Level I](https://www.cec.org/north-american-environmental-atlas/terrestrial-ecoregions-level-i/),
  edition 2.0, with Agriculture and Agri-Food Canada, the US EPA, and Mexico's
  Instituto Nacional de Estadistica y Geografia (INEGI). CC BY 4.0.
- Colony coordinates from Vidal, O., & Rendón-Salinas, E. (2014). [Dynamics and trends of overwintering colonies of the monarch butterfly in Mexico](https://doi.org/10.1016/j.biocon.2014.09.041). Biological Conservation, 180, 165–175, Table 2.
- Mexican town coordinates from the [INEGI locality catalog](https://www.inegi.org.mx/servicios/catalogounico.html).
- Historical colony names from [USGS Open-File Report 2020-1150](https://pubs.usgs.gov/publication/ofr20201150), Table 1.
