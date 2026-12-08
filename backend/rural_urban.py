import re
import sqlite3
from pathlib import Path
from typing import Any, Optional

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
DOMESTIC_CSV = BASE_DIR / "monarch_tables/Monarch_Watch_Domestic_Tag_Recoveries_Seasons_2017_2025.csv"
MEXICO_CSV = BASE_DIR / "monarch_tables/Monarch_Watch_Tag_Recoveries_Central_Mexico.csv"

VALID_LOCATION_TYPES = ("Rural", "City", "Unknown")

# Rural clues in domestic location names when classifying from the CSV alone
_RURAL_PATTERN = re.compile(
    r"\b(twp|township|county|rural|rd|road|hwy|highway|farm|ranch|park|refuge|sanctuary|"
    r"preserve|reserve|forest|lake|island|camp|trail|creek|wildlife|nature center|valley|ridge)\b",
    re.IGNORECASE,
)
_MEXICO_CITIES = {"atlautla", "ixtlahuaca", "ocampo", "toluca de lerdo", "valle de bravo"}
_MEXICO_RURAL = {
    "angangueo",
    "canada del salto",
    "cerro altamirano",
    "cerro pelon",
    "chivati-huacal",
    "el rosario",
    "las palmas",
    "las palomas",
    "mil cumbres",
    "piedra herrada",
    "san andres",
    "san francisco oxtotilpan",
    "sierra chincua",
}

try:
    from backend.weather import resolve_db_path
except ImportError:
    try:
        from backend.db import DB_PATH as SHARED_DB_PATH
    except ImportError:
        SHARED_DB_PATH = Path("monarch_data.db")

    def resolve_db_path(db_path: Optional[Path | str] = None) -> Path:
        if db_path is not None:
            return Path(db_path)
        for candidate in (Path(SHARED_DB_PATH), BASE_DIR / "monarch.db", Path("monarch.db")):
            if candidate.exists():
                return candidate
        return Path(SHARED_DB_PATH)


def _classify_domestic(location_name: str, zip_pc: str) -> str:
    # shortcut: CSV-only heuristic without external geocoding; upgrade if offline GeoNames lookup is added
    if not location_name:
        return "Unknown"
    if _RURAL_PATTERN.search(location_name):
        return "Rural"
    if not zip_pc:
        return "Unknown"
    return "City"


def _classify_mexico(location_name: str) -> str:
    key = location_name.casefold()
    if not key:
        return "Unknown"
    if key in _MEXICO_CITIES:
        return "City"
    if key in _MEXICO_RURAL or _RURAL_PATTERN.search(key):
        return "Rural"
    return "Unknown"


def init_rural_urban_table(db_path: Optional[Path | str] = None) -> Path:
    """Create the rural_urban table and drop any legacy location_type column from recoveries."""
    target_db = resolve_db_path(db_path)
    target_db.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(target_db)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS rural_urban (
                tag_code TEXT NOT NULL,
                recovery_date TEXT NOT NULL,
                location_name TEXT NOT NULL,
                location_type TEXT NOT NULL CHECK (location_type IN ('Rural', 'City', 'Unknown')),
                PRIMARY KEY (tag_code, recovery_date, location_name)
            )
            """
        )
        tables = {
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        if "recoveries" in tables:
            cols = {r[1] for r in conn.execute("PRAGMA table_info(recoveries)").fetchall()}
            if "location_type" in cols:
                conn.execute("DROP INDEX IF EXISTS idx_loc_type")
                conn.execute("ALTER TABLE recoveries DROP COLUMN location_type")
            # Normalize NULL location_name so NATURAL JOIN matches primary key cleanly
            conn.execute("UPDATE recoveries SET location_name = '' WHERE location_name IS NULL")
        conn.commit()
    finally:
        conn.close()

    return target_db


def _build_rows_from_csvs(
    domestic_csv: Path = DOMESTIC_CSV,
    mexico_csv: Path = MEXICO_CSV,
) -> list[tuple[str, str, str, str]]:
    records: dict[tuple[str, str, str], str] = {}
    rank = {"Unknown": 0, "Rural": 1, "City": 2}

    if domestic_csv.exists():
        dom = pd.read_csv(domestic_csv, dtype=str).fillna("")
        parsed_dates = pd.to_datetime(dom["Date"], format="%m/%d/%y", errors="coerce")
        dom["iso_date"] = parsed_dates.dt.strftime("%Y-%m-%d").fillna(dom["Date"].str.strip())
        for tag, rec_date, loc, zip_pc in zip(
            dom["Tag Code"], dom["iso_date"], dom["City/Location"], dom["ZIP/PC"]
        ):
            key = (tag.strip(), rec_date.strip(), loc.strip())
            loc_type = _classify_domestic(key[2], zip_pc.strip())
            if key not in records or rank[loc_type] > rank[records[key]]:
                records[key] = loc_type

    if mexico_csv.exists():
        mex = pd.read_csv(mexico_csv, dtype=str).fillna("")
        for tag, loc in zip(mex["Tag Code"], mex["Location"]):
            key = (tag.strip(), "Unknown", loc.strip())
            loc_type = _classify_mexico(key[2])
            if key not in records or rank[loc_type] > rank[records[key]]:
                records[key] = loc_type

    return [(tag, rec_date, loc, loc_type) for (tag, rec_date, loc), loc_type in records.items()]


def sync_rural_urban_table(
    db_path: Optional[Path | str] = None,
    domestic_csv: Path = DOMESTIC_CSV,
    mexico_csv: Path = MEXICO_CSV,
) -> int:
    """Populate rural_urban from the Domestic and Central Mexico CSV files."""
    target_db = init_rural_urban_table(db_path)
    rows = _build_rows_from_csvs(domestic_csv, mexico_csv)

    conn = sqlite3.connect(target_db)
    try:
        conn.executemany(
            """
            INSERT OR REPLACE INTO rural_urban (tag_code, recovery_date, location_name, location_type)
            VALUES (?, ?, ?, ?)
            """,
            rows,
        )
        conn.commit()
    finally:
        conn.close()

    return len(rows)


def upsert_location_type(
    tag_code: str,
    recovery_date: str,
    location_name: str,
    location_type: str,
    db_path: Optional[Path | str] = None,
) -> dict[str, Any]:
    """Create or update a single rural_urban record."""
    if location_type not in VALID_LOCATION_TYPES:
        raise ValueError(f"location_type must be one of {VALID_LOCATION_TYPES}, got {location_type!r}")

    target_db = init_rural_urban_table(db_path)
    key = (tag_code.strip(), recovery_date.strip(), location_name.strip())

    conn = sqlite3.connect(target_db)
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO rural_urban (tag_code, recovery_date, location_name, location_type)
            VALUES (?, ?, ?, ?)
            """,
            (*key, location_type),
        )
        conn.commit()
    finally:
        conn.close()

    return {
        "tag_code": key[0],
        "recovery_date": key[1],
        "location_name": key[2],
        "location_type": location_type,
    }


def read_location_type(
    tag_code: str,
    recovery_date: str,
    location_name: str,
    db_path: Optional[Path | str] = None,
) -> Optional[dict[str, Any]]:
    """Read a single rural_urban record by its composite key."""
    target_db = init_rural_urban_table(db_path)
    conn = sqlite3.connect(target_db)
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            """
            SELECT tag_code, recovery_date, location_name, location_type
            FROM rural_urban
            WHERE tag_code = ? AND recovery_date = ? AND location_name = ?
            """,
            (tag_code.strip(), recovery_date.strip(), location_name.strip()),
        ).fetchone()
        return dict(row) if row is not None else None
    finally:
        conn.close()


def read_recoveries_with_location_type(db_path: Optional[Path | str] = None) -> pd.DataFrame:
    """Read recoveries joined with rural_urban via NATURAL LEFT JOIN."""
    target_db = init_rural_urban_table(db_path)
    conn = sqlite3.connect(target_db)
    try:
        tables = {
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        if "recoveries" not in tables:
            return pd.DataFrame()

        count = conn.execute("SELECT COUNT(*) FROM rural_urban").fetchone()[0]
    finally:
        conn.close()

    if count == 0:
        sync_rural_urban_table(target_db)

    conn = sqlite3.connect(target_db)
    try:
        return pd.read_sql_query(
            """
            SELECT tag_code,
                   recovery_date,
                   location_name,
                   source,
                   COALESCE(location_type, 'Unknown') AS location_type
            FROM recoveries
            NATURAL LEFT JOIN rural_urban
            """,
            conn,
        )
    finally:
        conn.close()


def get_repeat_tag_locations(db_path: Optional[Path | str] = None) -> pd.DataFrame:
    """Return tags spotted more than once using a nested subquery."""
    target_db = init_rural_urban_table(db_path)
    conn = sqlite3.connect(target_db)
    try:
        return pd.read_sql_query(
            """
            SELECT tag_code, recovery_date, location_name, location_type
            FROM rural_urban
            WHERE tag_code IN (
                SELECT tag_code
                FROM rural_urban
                GROUP BY tag_code
                HAVING COUNT(*) > 1
            )
            ORDER BY tag_code, recovery_date
            """,
            conn,
        )
    finally:
        conn.close()


def get_location_type_counts(db_path: Optional[Path | str] = None) -> pd.DataFrame:
    """Summarize Rural, City, and Unknown counts using a nested query over NATURAL LEFT JOIN."""
    target_db = init_rural_urban_table(db_path)
    conn = sqlite3.connect(target_db)
    try:
        return pd.read_sql_query(
            """
            SELECT location_type, COUNT(*) AS recovery_count
            FROM (
                SELECT COALESCE(location_type, 'Unknown') AS location_type
                FROM recoveries
                NATURAL LEFT JOIN rural_urban
            )
            GROUP BY location_type
            ORDER BY recovery_count DESC
            """,
            conn,
        )
    finally:
        conn.close()
