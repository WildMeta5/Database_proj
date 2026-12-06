from datetime import datetime, timedelta
import sqlite3
from pathlib import Path
from typing import Any, Optional
import requests

try:
    from backend.db import DB_PATH as SHARED_DB_PATH
except ImportError:
    SHARED_DB_PATH = Path("monarch_data.db")


def resolve_db_path(db_path: Optional[Path | str] = None) -> Path:
    if db_path is not None:
        return Path(db_path)

    primary = Path(SHARED_DB_PATH)
    fallback = Path("monarch.db")

    if primary.exists():
        return primary
    if fallback.exists():
        return fallback
    return primary


def init_weather_table(db_path: Optional[Path | str] = None) -> Path:
    target_db = resolve_db_path(db_path)
    target_db.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(target_db)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS weather_history (
                lat_key REAL NOT NULL,
                lon_key REAL NOT NULL,
                obs_date TEXT NOT NULL,
                temp_max_c REAL,
                temp_min_c REAL,
                temp_mean_c REAL,
                precip_mm REAL,
                wind_max_kmh REAL,
                wind_dir_deg REAL,
                PRIMARY KEY (lat_key, lon_key, obs_date)
            )
            """
        )
        conn.commit()
    finally:
        conn.close()

    return target_db


def _make_coord_keys(latitude: float, longitude: float) -> tuple[float, float]:
    return round(float(latitude), 2), round(float(longitude), 2)

KMH_TO_MPH = 0.621371

def _format_row(
    row: sqlite3.Row,
    location_key: str,
    latitude: float,
    longitude: float,
    travel_date: str,
    from_cache: bool,
    db_path: Path,
) -> dict[str, Any]:
    temp_max = row["temp_max_c"]
    temp_min = row["temp_min_c"]
    wind_max_kmh = row["wind_max_kmh"]
    precip = row["precip_mm"]

    wind_max_mph = (
        round(float(wind_max_kmh) * KMH_TO_MPH, 1)
        if wind_max_kmh is not None
        else None
    )

    parts = []
    if temp_max is not None:
        parts.append(f"High {temp_max}°C")
    if temp_min is not None:
        parts.append(f"Low {temp_min}°C")
    if wind_max_mph is not None:
        parts.append(f"Wind {wind_max_mph} mph")
    if precip is not None:
        parts.append(f"Precip {precip} mm")

    return {
        "location_key": location_key,
        "latitude": latitude,
        "longitude": longitude,
        "lat_key": row["lat_key"],
        "lon_key": row["lon_key"],
        "travel_date": travel_date,
        "obs_date": row["obs_date"],
        "temperature_c": temp_max,
        "temp_min_c": temp_min,
        "temp_mean_c": row["temp_mean_c"],
        "wind_max_kmh": wind_max_kmh,
        "wind_speed_kmh": wind_max_kmh,
        "wind_max_mph": wind_max_mph,
        "wind_speed_mph": wind_max_mph,
        "wind_dir_deg": row["wind_dir_deg"],
        "precipitation_mm": precip,
        "weather_summary": " | ".join(parts) if parts else "Weather data unavailable",
        "from_cache": from_cache,
        "db_path": str(db_path),
    }


def _fetch_open_meteo(latitude: float, longitude: float, obs_date: str) -> dict[str, Any]:
    parsed_date = datetime.strptime(str(obs_date).strip(), "%Y-%m-%d").date()
    today = datetime.now().date()
    use_archive = parsed_date < (today - timedelta(days=7))
    url = (
        "https://archive-api.open-meteo.com/v1/archive"
        if use_archive
        else "https://api.open-meteo.com/v1/forecast"
    )

    params = {
        "latitude": float(latitude),
        "longitude": float(longitude),
        "start_date": parsed_date.isoformat(),
        "end_date": parsed_date.isoformat(),
        "daily": (
            "temperature_2m_max,temperature_2m_min,temperature_2m_mean,"
            "precipitation_sum,wind_speed_10m_max,wind_direction_10m_dominant"
        ),
        "timezone": "auto",
    }
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    daily = resp.json().get("daily", {})

    return {
        "temp_max_c": (daily.get("temperature_2m_max") or [None])[0],
        "temp_min_c": (daily.get("temperature_2m_min") or [None])[0],
        "temp_mean_c": (daily.get("temperature_2m_mean") or [None])[0],
        "precip_mm": (daily.get("precipitation_sum") or [None])[0],
        "wind_max_kmh": (daily.get("wind_speed_10m_max") or [None])[0],
        "wind_dir_deg": (daily.get("wind_direction_10m_dominant") or [None])[0],
    }


def get_weather_for_travel(
    location_key: str,
    latitude: float,
    longitude: float,
    travel_date: str,
    db_path: Optional[Path | str] = None,
) -> dict[str, Any]:
    target_db = init_weather_table(db_path)
    lat_key, lon_key = _make_coord_keys(latitude, longitude)
    date_str = str(travel_date).strip()

    conn = sqlite3.connect(target_db)
    conn.row_factory = sqlite3.Row

    try:
        cached = conn.execute(
            """
            SELECT lat_key, lon_key, obs_date, temp_max_c, temp_min_c,
                   temp_mean_c, precip_mm, wind_max_kmh, wind_dir_deg
            FROM weather_history
            WHERE lat_key = ? AND lon_key = ? AND obs_date = ?
            """,
            (lat_key, lon_key, date_str),
        ).fetchone()

        if cached is not None:
            return _format_row(
                cached,
                location_key=location_key,
                latitude=latitude,
                longitude=longitude,
                travel_date=date_str,
                from_cache=True,
                db_path=target_db,
            )

        fetched = _fetch_open_meteo(latitude, longitude, date_str)

        conn.execute(
            """
            INSERT OR REPLACE INTO weather_history (
                lat_key, lon_key, obs_date, temp_max_c, temp_min_c,
                temp_mean_c, precip_mm, wind_max_kmh, wind_dir_deg
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                lat_key,
                lon_key,
                date_str,
                fetched["temp_max_c"],
                fetched["temp_min_c"],
                fetched["temp_mean_c"],
                fetched["precip_mm"],
                fetched["wind_max_kmh"],
                fetched["wind_dir_deg"],
            ),
        )
        conn.commit()

        inserted = conn.execute(
            """
            SELECT lat_key, lon_key, obs_date, temp_max_c, temp_min_c,
                   temp_mean_c, precip_mm, wind_max_kmh, wind_dir_deg
            FROM weather_history
            WHERE lat_key = ? AND lon_key = ? AND obs_date = ?
            """,
            (lat_key, lon_key, date_str),
        ).fetchone()

        return _format_row(
            inserted,
            location_key=location_key,
            latitude=latitude,
            longitude=longitude,
            travel_date=date_str,
            from_cache=False,
            db_path=target_db,
        )
    finally:
        conn.close()