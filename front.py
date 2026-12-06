import hashlib
import importlib.util
import os
import sqlite3
import sys
import zipfile
from pathlib import Path

import folium
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from streamlit_folium import st_folium

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

try:
    from backend.db import CSV_PATH as SHARED_CSV_PATH
    from backend.db import DB_PATH as SHARED_DB_PATH
except ImportError:
    SHARED_DB_PATH = BASE_DIR / "monarch_data.db"
    SHARED_CSV_PATH = BASE_DIR / "monarch_tables/Monarch_Watch_Domestic_Tag_Recoveries_Seasons_2017_2025.csv"

try:
    from backend.weather import get_weather_for_travel, resolve_db_path

    WEATHER_AVAILABLE = True
except ImportError:
    WEATHER_AVAILABLE = False

    def resolve_db_path(db_path=None) -> Path:
        if db_path is not None:
            return Path(db_path)
        for candidate in (Path(SHARED_DB_PATH), BASE_DIR / "monarch.db", Path("monarch.db")):
            if candidate.exists():
                return candidate
        return Path(SHARED_DB_PATH)


STATS_PAGE_PATH = BASE_DIR / "pages" / "Stats_and_Charts.py"
render_stats_page = None
stats_load_error = None

if STATS_PAGE_PATH.exists():
    try:
        spec = importlib.util.spec_from_file_location("stats_and_charts_page", STATS_PAGE_PATH)
        if spec and spec.loader:
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            render_stats_page = getattr(module, "render_stats_page", None)
            if render_stats_page is None:
                stats_load_error = "`render_stats_page` function was not found in `pages/Stats_and_Charts.py`."
    except Exception as exc:
        stats_load_error = f"Error loading `pages/Stats_and_Charts.py`: {exc}"
else:
    stats_load_error = f"File does not exist at: `{STATS_PAGE_PATH}`"


DB_PATH = str(resolve_db_path())
FILE_1 = str(SHARED_CSV_PATH)
FILE_2 = str(BASE_DIR / "monarch_tables/Monarch_Watch_Central_Mexico_Tag_Recoveries.csv")
REF_DIR = str(BASE_DIR / "ref_data")

st.set_page_config(page_title="Monarch Flyway & Ping Map", page_icon="🦋", layout="wide")

if st.query_params.get("page") == "stats":
    if callable(render_stats_page):
        render_stats_page()
    else:
        st.warning(stats_load_error or "Stats page module (`pages/Stats_and_Charts.py`) not found.")
    st.stop()


def format_weather_summary(record: dict) -> str:
    summary = record.get("weather_summary") or "Weather data unavailable"
    cache_tag = "Cached in SQLite" if record.get("from_cache") else "Fetched live & cached"
    return f"{summary} ({cache_tag})"


def render_monarch_flight_banner(
    height_px: int = 84,
    flap_speed_sec: float = 0.25,
    fly_speed_sec: float = 14.0,
) -> None:
    """Render Monarch-style butterflies flapping wings and flying left-to-right."""
    html_code = f"""
    <!doctype html>
    <html>
    <head>
      <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        html, body {{
          width: 100%;
          height: 100%;
          background: transparent;
          overflow: hidden;
        }}
        .monarch-flight-strip {{
          position: relative;
          width: 100%;
          height: {height_px}px;
          overflow: hidden;
          border-radius: 10px;
          background: linear-gradient(
            90deg,
            rgba(249, 115, 22, 0.14) 0%,
            rgba(56, 189, 248, 0.14) 50%,
            rgba(249, 115, 22, 0.14) 100%
          );
          border: 1px solid rgba(251, 146, 60, 0.35);
        }}
        .monarch-unit {{
          position: absolute;
          left: -90px;
          animation: flyLeftToRight {fly_speed_sec}s linear infinite;
        }}
        .monarch-unit.m1 {{
          top: 12px;
          animation-delay: 0s;
        }}
        .monarch-unit.m2 {{
          top: 34px;
          animation-duration: {fly_speed_sec * 1.2}s;
          animation-delay: -{fly_speed_sec * 0.35:.2f}s;
        }}
        .monarch-unit.m3 {{
          top: 20px;
          animation-duration: {fly_speed_sec * 0.9}s;
          animation-delay: -{fly_speed_sec * 0.7:.2f}s;
        }}
        .monarch-wings {{
          transform-origin: 60px 52px;
          animation: monarchFlap {flap_speed_sec}s ease-in-out infinite alternate;
        }}
        .monarch-unit.m2 .monarch-wings {{
          animation-duration: {flap_speed_sec * 1.15:.2f}s;
        }}
        .monarch-unit.m3 .monarch-wings {{
          animation-duration: {flap_speed_sec * 0.92:.2f}s;
        }}
        @keyframes flyLeftToRight {{
          0% {{
            transform: translateX(0px) translateY(0px) rotate(6deg);
          }}
          25% {{
            transform: translateX(28vw) translateY(-8px) rotate(-4deg);
          }}
          50% {{
            transform: translateX(56vw) translateY(7px) rotate(8deg);
          }}
          75% {{
            transform: translateX(84vw) translateY(-6px) rotate(-3deg);
          }}
          100% {{
            transform: translateX(calc(100vw + 140px)) translateY(0px) rotate(5deg);
          }}
        }}
        @keyframes monarchFlap {{
          0% {{
            transform: scaleY(1);
          }}
          100% {{
            transform: scaleY(0.22);
          }}
        }}
      </style>
    </head>
    <body>
      <div class="monarch-flight-strip" aria-hidden="true">
        <div class="monarch-unit m1">
          <svg width="56" height="46" viewBox="0 0 120 100">
            <g class="monarch-wings">
              <path d="M58,48 C34,10 4,14 10,45 C14,63 38,60 58,52 Z" fill="#f97316" stroke="#111827" stroke-width="4"/>
              <path d="M62,48 C86,10 116,14 110,45 C106,63 82,60 62,52 Z" fill="#f97316" stroke="#111827" stroke-width="4"/>
              <path d="M58,52 C33,58 18,80 34,90 C48,96 56,76 58,56 Z" fill="#fb923c" stroke="#111827" stroke-width="4"/>
              <path d="M62,52 C87,58 102,80 86,90 C72,96 64,76 62,56 Z" fill="#fb923c" stroke="#111827" stroke-width="4"/>
              <line x1="56" y1="45" x2="22" y2="27" stroke="#111827" stroke-width="2.5"/>
              <line x1="48" y1="50" x2="18" y2="45" stroke="#111827" stroke-width="2.2"/>
              <line x1="64" y1="45" x2="98" y2="27" stroke="#111827" stroke-width="2.5"/>
              <line x1="72" y1="50" x2="102" y2="45" stroke="#111827" stroke-width="2.2"/>
              <circle cx="15" cy="29" r="2.2" fill="#ffffff"/>
              <circle cx="105" cy="29" r="2.2" fill="#ffffff"/>
            </g>
            <ellipse cx="60" cy="54" rx="3.5" ry="20" fill="#111827"/>
          </svg>
        </div>

        <div class="monarch-unit m2">
          <svg width="46" height="38" viewBox="0 0 120 100">
            <g class="monarch-wings">
              <path d="M58,48 C34,10 4,14 10,45 C14,63 38,60 58,52 Z" fill="#f97316" stroke="#111827" stroke-width="4"/>
              <path d="M62,48 C86,10 116,14 110,45 C106,63 82,60 62,52 Z" fill="#f97316" stroke="#111827" stroke-width="4"/>
              <path d="M58,52 C33,58 18,80 34,90 C48,96 56,76 58,56 Z" fill="#fb923c" stroke="#111827" stroke-width="4"/>
              <path d="M62,52 C87,58 102,80 86,90 C72,96 64,76 62,56 Z" fill="#fb923c" stroke="#111827" stroke-width="4"/>
            </g>
            <ellipse cx="60" cy="54" rx="3.5" ry="20" fill="#111827"/>
          </svg>
        </div>

        <div class="monarch-unit m3">
          <svg width="50" height="41" viewBox="0 0 120 100">
            <g class="monarch-wings">
              <path d="M58,48 C34,10 4,14 10,45 C14,63 38,60 58,52 Z" fill="#f97316" stroke="#111827" stroke-width="4"/>
              <path d="M62,48 C86,10 116,14 110,45 C106,63 82,60 62,52 Z" fill="#f97316" stroke="#111827" stroke-width="4"/>
              <path d="M58,52 C33,58 18,80 34,90 C48,96 56,76 58,56 Z" fill="#fb923c" stroke="#111827" stroke-width="4"/>
              <path d="M62,52 C87,58 102,80 86,90 C72,96 64,76 62,56 Z" fill="#fb923c" stroke="#111827" stroke-width="4"/>
            </g>
            <ellipse cx="60" cy="54" rx="3.5" ry="20" fill="#111827"/>
          </svg>
        </div>
      </div>
    </body>
    </html>
    """
    components.html(html_code, height=height_px + 8)


render_monarch_flight_banner(height_px=84, flap_speed_sec=0.25, fly_speed_sec=14.0)

st.title("Monarch Migration Ping & Flyway Map")
st.caption("Click any butterfly ping or flyway marker to inspect details, or open the Stats window.")

st.markdown(
    """
    <a href="?page=stats" target="_blank" style="
        display: inline-block;
        padding: 0.45rem 0.9rem;
        background-color: #1f6feb;
        color: white;
        text-decoration: none;
        border-radius: 6px;
        font-weight: 600;
    ">📊 Open Stats & Charts in New Window</a>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def load_dynamic_place_coords(ref_dir: str) -> dict[str, tuple[float, float]]:
    """Build a {place_name_lower: (lat, lon)} lookup from local ref_data files."""
    coords_by_pop: dict[str, tuple[float, float, int]] = {}

    if not os.path.isdir(ref_dir):
        return {}

    for root, _, files in os.walk(ref_dir):
        for fname in files:
            fpath = os.path.join(root, fname)
            lower_name = fname.lower()

            if lower_name.endswith((".csv", ".tsv", ".txt")) and "cities500" not in lower_name:
                sep = "\t" if lower_name.endswith(".tsv") else ","
                try:
                    df = pd.read_csv(fpath, sep=sep, low_memory=False)
                except Exception:
                    continue

                lat_col = next(
                    (c for c in df.columns if c.lower() in {"lat", "latitude", "intptlat"}),
                    None,
                )
                lon_col = next(
                    (c for c in df.columns if c.lower() in {"lon", "lng", "long", "longitude", "intptlong"}),
                    None,
                )
                name_col = next(
                    (c for c in df.columns if any(k in c.lower() for k in ("city", "name", "place", "location"))),
                    None,
                )

                if lat_col and lon_col and name_col:
                    for _, r in df[[name_col, lat_col, lon_col]].dropna().iterrows():
                        place = str(r[name_col]).strip().lower()
                        try:
                            lat, lon = float(r[lat_col]), float(r[lon_col])
                        except (ValueError, TypeError):
                            continue
                        if len(place) >= 3 and place not in coords_by_pop:
                            coords_by_pop[place] = (lat, lon, 0)

            if "cities500" in lower_name and lower_name.endswith((".zip", ".txt")):
                try:
                    if lower_name.endswith(".zip"):
                        with zipfile.ZipFile(fpath, "r") as zf:
                            txt_name = next((n for n in zf.namelist() if n.endswith(".txt")), None)
                            if not txt_name:
                                continue
                            raw_lines = zf.read(txt_name).decode("utf-8", errors="replace").splitlines()
                    else:
                        with open(fpath, "r", encoding="utf-8", errors="replace") as f:
                            raw_lines = f.read().splitlines()

                    for line in raw_lines:
                        parts = line.split("\t")
                        if len(parts) < 15:
                            continue
                        country = parts[8].strip().upper()
                        if country not in {"US", "MX", "CA"}:
                            continue
                        try:
                            lat = float(parts[4])
                            lon = float(parts[5])
                            pop = int(parts[14] or 0)
                        except ValueError:
                            continue

                        for raw_place in (parts[1], parts[2]):
                            key = raw_place.strip().lower()
                            if len(key) >= 3:
                                existing = coords_by_pop.get(key)
                                if existing is None or pop > existing[2]:
                                    coords_by_pop[key] = (lat, lon, pop)
                except Exception:
                    continue

    return {k: (v[0], v[1]) for k, v in coords_by_pop.items()}


def resolve_coords_from_files(
    loc_text: str,
    seed_key: str,
    place_lookup: dict[str, tuple[float, float]],
):
    text = (loc_text or "").lower()
    if not text or not place_lookup:
        return None, None

    for key in sorted(place_lookup.keys(), key=len, reverse=True):
        if key in text:
            base_lat, base_lon = place_lookup[key]
            digest = hashlib.md5(seed_key.encode("utf-8")).hexdigest()
            lat_off = ((int(digest[:4], 16) / 0xFFFF) - 0.5) * 0.25
            lon_off = ((int(digest[4:8], 16) / 0xFFFF) - 0.5) * 0.25
            return round(base_lat + lat_off, 4), round(base_lon + lon_off, 4)

    return None, None


@st.cache_data(show_spinner=False)
def get_recoveries_df(db_path: str, db_mtime: float) -> pd.DataFrame:
    if not os.path.exists(db_path):
        return pd.DataFrame()
    conn = sqlite3.connect(db_path)
    try:
        tables = {
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        if "recoveries" not in tables:
            return pd.DataFrame()
        return pd.read_sql_query(
            "SELECT tag_code, recovery_date, location_name, source, location_type FROM recoveries",
            conn,
        )
    finally:
        conn.close()


@st.cache_data(show_spinner=False)
def build_pings_df(
    db_path: str,
    db_mtime: float,
    file_1: str,
    file_2: str,
    ref_dir: str,
    max_pings: int,
) -> pd.DataFrame:
    reference_pings = [
        {"tag": "MW-PING-01", "location": "Austin / Central Texas Funnel, TX", "type": "City", "date": "2024-10-18", "lat": 30.2672, "lon": -97.7431, "notes": "Peak autumn convergence corridor"},
        {"tag": "MW-PING-02", "location": "Santa Rosa / Lower RGV, TX", "type": "Rural", "date": "2024-10-29", "lat": 26.2626, "lon": -97.6264, "notes": "South Texas staging & nectar stop"},
        {"tag": "MW-PING-03", "location": "El Rosario Sanctuary, Michoacán", "type": "Rural", "date": "2025-01-14", "lat": 19.5889, "lon": -100.2708, "notes": "Oyamel fir overwintering colony"},
        {"tag": "MW-PING-04", "location": "Minneapolis / Twin Cities, MN", "type": "City", "date": "2024-09-12", "lat": 44.9778, "lon": -93.2650, "notes": "Upper Midwest tagging origin"},
    ]

    pings = pd.DataFrame(reference_pings)
    db_data = get_recoveries_df(db_path, db_mtime)
    place_lookup = load_dynamic_place_coords(ref_dir)

    db_pings = []
    if not db_data.empty and place_lookup:
        per_source = max(1, max_pings // 2)
        for src_name in ["Domestic", "Central Mexico"]:
            subset = db_data[db_data["source"] == src_name] if "source" in db_data.columns else db_data
            added = 0
            for idx, r in subset.iterrows():
                lat, lon = resolve_coords_from_files(
                    str(r["location_name"]),
                    f"{r['tag_code']}-{idx}",
                    place_lookup,
                )
                if lat is not None and lon is not None:
                    db_pings.append({
                        "tag": str(r["tag_code"]),
                        "location": str(r["location_name"]),
                        "type": str(r["location_type"] or "Unknown"),
                        "date": str(r["recovery_date"]),
                        "lat": lat,
                        "lon": lon,
                        "notes": f"Source: {r['source']}",
                    })
                    added += 1
                    if added >= per_source:
                        break

    if db_pings:
        pings = pd.DataFrame(db_pings)

    for csv_path, src_label in [(file_1, "Domestic"), (file_2, "Central Mexico")]:
        if os.path.exists(csv_path):
            tmp = pd.read_csv(csv_path, low_memory=False)
            lat_col = next((c for c in tmp.columns if c.lower() in ["lat", "latitude"]), None)
            lon_col = next((c for c in tmp.columns if c.lower() in ["lon", "lng", "long", "longitude"]), None)
            if lat_col and lon_col:
                sub = tmp[[lat_col, lon_col]].dropna().head(max_pings)
                extra = pd.DataFrame({
                    "tag": [f"{src_label[:3].upper()}-{i}" for i in range(len(sub))],
                    "location": f"{src_label} Recovery",
                    "type": "Unknown",
                    "date": "See DB",
                    "lat": pd.to_numeric(sub[lat_col], errors="coerce"),
                    "lon": pd.to_numeric(sub[lon_col], errors="coerce"),
                    "notes": f"Plotted from {src_label} CSV coordinates",
                }).dropna(subset=["lat", "lon"])
                pings = pd.concat([pings, extra], ignore_index=True)

    return pings


@st.cache_data(show_spinner=False)
def cached_travel_weather(
    location_key: str,
    lat: float,
    lon: float,
    travel_date: str,
    db_path: str,
) -> str:
    if not WEATHER_AVAILABLE:
        return "Weather module (`backend/weather.py`) not found"
    try:
        weather_record = get_weather_for_travel(
            location_key=location_key,
            latitude=lat,
            longitude=lon,
            travel_date=travel_date,
            db_path=db_path,
        )
        return format_weather_summary(weather_record)
    except Exception as exc:
        return f"Weather lookup unavailable ({exc})"


with st.sidebar:
    st.header("Database Controls")
    st.caption(f"Active DB: `{DB_PATH}`")
    if st.button("Refresh Cache & Reload", width="stretch"):
        st.cache_data.clear()
        st.rerun()

    loc_filter = st.multiselect(
        "Filter Ping Type",
        options=["City", "Rural", "Unknown"],
        default=["City", "Rural", "Unknown"],
    )

    max_pings = st.slider("Max Tag Pings on Map", min_value=50, max_value=1000, value=250, step=50)

flyway_routes = [
    {
        "name": "Great Lakes to Central Texas Flyway",
        "color": "#e11d48",
        "coords": [[45.0, -84.0], [41.5, -88.0], [36.0, -94.5], [30.5, -97.8], [23.5, -99.5], [19.6, -100.2]],
        "info": "Northern & Midwestern monarchs funnel southward toward Central Texas before continuing to Michoacán.",
    },
    {
        "name": "Northeast / Mid-Atlantic Coastal Route",
        "color": "#f97316",
        "coords": [[42.4, -71.1], [39.0, -76.5], [35.2, -80.8], [31.5, -88.0], [30.5, -97.8]],
        "info": "Atlantic/Appalachian movement feeding into the Gulf/Central Texas corridor.",
    },
]

db_mtime = os.path.getmtime(DB_PATH) if os.path.exists(DB_PATH) else 0.0
db_df = get_recoveries_df(DB_PATH, db_mtime)
pings_df = build_pings_df(DB_PATH, db_mtime, FILE_1, FILE_2, REF_DIR, max_pings)

if loc_filter and not pings_df.empty:
    pings_df = pings_df[pings_df["type"].isin(loc_filter)]

m = folium.Map(location=[31.0, -96.0], zoom_start=4, tiles=None)
folium.TileLayer(
    tiles="https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    attr="&copy; OpenStreetMap contributors",
    name="OpenStreetMap",
).add_to(m)

for route in flyway_routes:
    folium.PolyLine(
        locations=route["coords"],
        color=route["color"],
        weight=4,
        opacity=0.85,
        tooltip=route["name"],
        popup=folium.Popup(f"<b>{route['name']}</b><br>{route['info']}", max_width=280),
    ).add_to(m)

color_map = {"City": "#2563eb", "Rural": "#16a34a", "Unknown": "#d97706"}
for _, row in pings_df.iterrows():
    label = f"{row['tag']} | {row['location']}"
    popup_html = (
        f"<b>Tag:</b> {row['tag']}<br>"
        f"<b>Location:</b> {row['location']}<br>"
        f"<b>Type:</b> {row['type']}<br>"
        f"<b>Date:</b> {row['date']}<br>"
        f"<b>Notes:</b> {row['notes']}"
    )
    folium.CircleMarker(
        location=[row["lat"], row["lon"]],
        radius=7,
        color=color_map.get(row["type"], "#334155"),
        fill=True,
        fill_opacity=0.85,
        tooltip=label,
        popup=folium.Popup(popup_html, max_width=300),
    ).add_to(m)

st.subheader("Interactive Map (Click a Ping or Route)")
map_state = st_folium(
    m,
    width="stretch",
    height=520,
    key="flyway_map",
    returned_objects=["last_object_clicked_tooltip", "last_object_clicked_popup"],
)

if "selected_ping" not in st.session_state:
    st.session_state["selected_ping"] = None

clicked_tip = (map_state or {}).get("last_object_clicked_tooltip")
clicked_popup = (map_state or {}).get("last_object_clicked_popup")

if clicked_tip and not pings_df.empty and "|" in str(clicked_tip):
    clicked_tag = str(clicked_tip).split("|")[0].strip()
    ping_match = pings_df[pings_df["tag"].astype(str) == clicked_tag]
    if not ping_match.empty:
        p = ping_match.iloc[0]
        st.session_state["selected_ping"] = {
            "tag": str(p["tag"]),
            "location": str(p["location"]),
            "type": str(p["type"]),
            "date": str(p["date"]),
            "lat": float(p["lat"]),
            "lon": float(p["lon"]),
            "notes": str(p["notes"]),
            "tooltip": str(clicked_tip),
            "popup": str(clicked_popup or ""),
        }

selected_ping = st.session_state.get("selected_ping")

st.subheader("Selected Ping / Route Details")
if selected_ping:
    st.info(f"**Selected:** {selected_ping['tooltip']}")
    if selected_ping.get("popup"):
        st.markdown(selected_ping["popup"], unsafe_allow_html=True)

    ping_date = selected_ping["date"].strip()
    if not ping_date or ping_date.lower() in {"see db", "nan", "none", "unknown"}:
        st.markdown("**Travel Weather:** No specific observation date (`See DB`) available for this ping.")
    else:
        weather_text = cached_travel_weather(
            selected_ping["location"],
            selected_ping["lat"],
            selected_ping["lon"],
            ping_date,
            DB_PATH,
        )
        st.markdown(f"**Travel Weather ({ping_date}):** {weather_text}")

    if not db_df.empty:
        clicked_tag = selected_ping["tag"]
        keyword = selected_ping["location"].split(",")[0].strip()
        exact_tag = db_df[db_df["tag_code"].astype(str) == clicked_tag]
        matches = exact_tag if not exact_tag.empty else db_df[
            db_df["location_name"].astype(str).str.contains(keyword, case=False, na=False)
        ]
        if not matches.empty:
            st.caption(f"Matching records in `{Path(DB_PATH).name}` for '{clicked_tag}' / '{keyword}':")
            st.dataframe(matches.head(25), width="stretch")
elif clicked_tip or clicked_popup:
    if clicked_tip:
        st.info(f"**Selected:** {clicked_tip}")
    if clicked_popup:
        st.markdown(clicked_popup, unsafe_allow_html=True)
else:
    st.caption("Click any butterfly ping dot or red/orange flyway line on the map above to inspect its details here.")