"""Summarize the landscape context recorded in Monarch Watch recoveries."""

import csv
import unicodedata

LOCATION_FIELDS = ("City/Location", "State/Province", "Country")
UNKNOWN_ECOREGION = "Ecoregion unclassified"


def location_key(row, location_fields):
    names = tuple((row[field] or "").strip() for field in location_fields)
    if location_fields == ("Location",):
        name = unicodedata.normalize("NFKD", names[0].casefold())
        return ("".join(char for char in name if not unicodedata.combining(char)),)
    return names


def load_ecoregions(path, location_fields, category_field="Ecoregion"):
    """Load the local location-to-landscape lookup."""
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source)
        required = {*location_fields, category_field}
        if not required.issubset(rows.fieldnames or []):
            raise ValueError(f"{path.name} must include {', '.join(sorted(required))}.")
        return {location_key(row, location_fields): row[category_field] for row in rows}


def landscape_counts(csv_path, *, central_mexico=False):
    """Count each recovery row once per season, using the source's season field."""
    location_fields = ("Location",) if central_mexico else LOCATION_FIELDS
    lookup_file = "central_mexico_site_ecoregions.csv" if central_mexico else "domestic_city_ecoregions.csv"
    category_field = "Landscape type" if central_mexico else "Ecoregion"
    landscapes = load_ecoregions(csv_path.with_name(lookup_file), location_fields, category_field)
    counts = {}
    with csv_path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source)
        season_field = "Report Season" if central_mexico else "Season"
        required = {season_field, *location_fields}
        if not required.issubset(rows.fieldnames or []):
            raise ValueError(f"{csv_path.name} must include {', '.join(sorted(required))}.")

        for row in rows:
            season = (row[season_field] or "").strip()
            if not season.isdecimal() or not 2017 <= int(season) <= 2025:
                continue

            category = landscapes.get(location_key(row, location_fields), UNKNOWN_ECOREGION)

            key = (season, category)
            counts[key] = counts.get(key, 0) + 1

    return [
        {"Season": season, "Landscape context": category, "Recovery reports": count}
        for (season, category), count in sorted(counts.items())
    ]
