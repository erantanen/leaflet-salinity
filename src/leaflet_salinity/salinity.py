from __future__ import annotations

from functools import lru_cache
import math
from numbers import Real
from pathlib import Path
import xml.etree.ElementTree as ET

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SALINITY_CSV = PROJECT_ROOT / "input" / "data_everything.csv"
TRACK_WEST = -135.0
TRACK_EAST = -123.0
LATITUDE_TOLERANCE = 0.25
LONGITUDE_BIN_WIDTH = 0.5
LONGITUDE_BIN_COUNT = int((TRACK_EAST - TRACK_WEST) / LONGITUDE_BIN_WIDTH)
EARTH_RADIUS_KM = 6371.0088
GPX_NAMESPACE = {"gpx": "http://www.topografix.com/GPX/1/1"}

DEPTH_BANDS = (
    {"key": "0-50", "label": "0-50 m", "min_depth_m": 0, "max_depth_m": 50},
    {"key": "50-100", "label": "50-100 m", "min_depth_m": 50, "max_depth_m": 100},
    {"key": "100-200", "label": "100-200 m", "min_depth_m": 100, "max_depth_m": 200},
    {"key": "200-500", "label": "200-500 m", "min_depth_m": 200, "max_depth_m": 500},
    {"key": "500-1000", "label": "500-1000 m", "min_depth_m": 500, "max_depth_m": 1000},
    {"key": ">1000", "label": ">1000 m", "min_depth_m": 1000, "max_depth_m": None},
)


class NoSectionObservations(ValueError):
    """Raised when a track and selected date have no salinity or temperature data."""


def _mean_or_none(value: object) -> float | None:
    if not isinstance(value, Real):
        return None
    numeric_value = float(value)
    if math.isnan(numeric_value):
        return None
    return round(numeric_value, 3)


def _range_or_none(values: pd.Series) -> list[float] | None:
    available = values.dropna()
    if available.empty:
        return None
    return [
        round(float(available.min()), 3),
        round(float(available.max()), 3),
    ]


@lru_cache(maxsize=1)
def _load_salinity_data() -> pd.DataFrame:
    if not SALINITY_CSV.is_file():
        raise FileNotFoundError(f"Salinity data file not found: {SALINITY_CSV}")

    data = pd.read_csv(
        SALINITY_CSV,
        usecols=["date", "lat", "long", "Depthm", "Salnty", "T_degC"],
        dtype={"date": "string"},
    )
    for column in ("lat", "long", "Depthm", "Salnty", "T_degC"):
        data[column] = pd.to_numeric(data[column], errors="coerce")
    return data


@lru_cache(maxsize=8)
def _load_track_elevations(track_latitude: int) -> tuple[tuple[float, float], ...]:
    track_path = PROJECT_ROOT / f"track_{track_latitude}.gpx"
    if not track_path.is_file():
        raise FileNotFoundError(f"Bathymetry GPX track not found: {track_path}")

    root = ET.parse(track_path).getroot()
    elevations = []
    for point in root.findall(".//gpx:trkpt", GPX_NAMESPACE):
        elevation = point.find("gpx:ele", GPX_NAMESPACE)
        if elevation is not None and elevation.text is not None:
            elevations.append((float(point.attrib["lon"]), float(elevation.text)))
    if not elevations:
        raise ValueError(f"No elevation points found in {track_path}")
    return tuple(sorted(elevations))


def _depth_at_longitude(
    longitude: float,
    elevations: tuple[tuple[float, float], ...],
) -> float:
    _, elevation = min(elevations, key=lambda point: abs(point[0] - longitude))
    return round(max(0.0, -elevation), 1)


def build_salinity_section(
    data: pd.DataFrame,
    track_latitude: int,
    year: int | None,
    month: int | None,
    elevations: tuple[tuple[float, float], ...],
) -> dict[str, object]:
    if track_latitude not in range(40, 48):
        raise ValueError("Track latitude must be between 40 and 47 degrees.")

    nearby = data.loc[
        data["lat"].between(
            track_latitude - LATITUDE_TOLERANCE,
            track_latitude + LATITUDE_TOLERANCE,
        )
        & data["long"].between(TRACK_WEST, TRACK_EAST)
        & data["date"].notna()
        & data["Depthm"].ge(0)
        & (data["Salnty"].notna() | data["T_degC"].notna())
    ].copy()
    if nearby.empty:
        raise NoSectionObservations(
            f"No salinity or temperature observations are available near track {track_latitude}."
        )

    nearby["year"] = nearby["date"].str.slice(0, 4)
    nearby["month"] = nearby["date"].str.slice(5, 7)
    available_years = sorted(int(value) for value in nearby["year"].dropna().unique())
    available_periods = [
        {"year": int(year_value), "month": int(month_value)}
        for year_value, month_value in (
            nearby[["year", "month"]]
            .dropna()
            .drop_duplicates()
            .sort_values(["year", "month"])
            .itertuples(index=False, name=None)
        )
    ]
    selected_year = year if year is not None else available_years[-1]
    year_rows = nearby.loc[nearby["year"] == str(selected_year)].copy()
    if year_rows.empty:
        raise NoSectionObservations(
            f"No salinity or temperature observations are available near track {track_latitude} in {selected_year}."
        )

    available_months = sorted(
        int(value) for value in year_rows["month"].dropna().unique()
    )
    selected = year_rows
    if month is not None:
        selected = year_rows.loc[year_rows["month"] == f"{month:02d}"].copy()
        if selected.empty:
            raise NoSectionObservations(
                f"No salinity or temperature observations are available near track {track_latitude} "
                f"in {selected_year}-{month:02d}."
            )

    band_labels = [band["key"] for band in DEPTH_BANDS]
    selected["depth_band"] = pd.cut(
        selected["Depthm"],
        bins=[0, 50, 100, 200, 500, 1000, math.inf],
        labels=band_labels,
        right=False,
    )
    selected = selected.dropna(subset=["depth_band"]).copy()
    selected["longitude_bin"] = (
        ((selected["long"] - TRACK_WEST) / LONGITUDE_BIN_WIDTH)
        .astype(int)
        .clip(upper=LONGITUDE_BIN_COUNT - 1)
    )
    selected["station_key"] = (
        selected["lat"].round(4).astype("string")
        + ","
        + selected["long"].round(4).astype("string")
    )
    selected["salinity_station_key"] = selected["station_key"].where(
        selected["Salnty"].notna()
    )
    selected["temperature_station_key"] = selected["station_key"].where(
        selected["T_degC"].notna()
    )

    distance_per_degree = (
        EARTH_RADIUS_KM * math.cos(math.radians(track_latitude)) * math.pi / 180
    )
    columns = []
    for longitude_bin in range(LONGITUDE_BIN_COUNT):
        longitude = TRACK_WEST + (longitude_bin + 0.5) * LONGITUDE_BIN_WIDTH
        columns.append(
            {
                "longitude_bin": longitude_bin,
                "longitude": round(longitude, 4),
                "distance_km": round((longitude - TRACK_WEST) * distance_per_degree, 2),
                "bottom_depth_m": _depth_at_longitude(longitude, elevations),
            }
        )

    grouped = (
        selected.groupby(["longitude_bin", "depth_band"], observed=True)
        .agg(
            mean_salinity=("Salnty", "mean"),
            sample_count=("Salnty", "count"),
            station_count=("salinity_station_key", "nunique"),
            mean_temperature=("T_degC", "mean"),
            temperature_sample_count=("T_degC", "count"),
            temperature_station_count=("temperature_station_key", "nunique"),
        )
        .reset_index()
    )
    cells = []
    for row in grouped.to_dict(orient="records"):
        longitude_bin = int(row["longitude_bin"])
        band = next(item for item in DEPTH_BANDS if item["key"] == str(row["depth_band"]))
        column = columns[longitude_bin]
        cells.append(
            {
                "longitude_bin": longitude_bin,
                "distance_km": column["distance_km"],
                "depth_band": band["key"],
                "min_depth_m": band["min_depth_m"],
                "max_depth_m": band["max_depth_m"],
                "mean_salinity": _mean_or_none(row["mean_salinity"]),
                "sample_count": int(row["sample_count"]),
                "station_count": int(row["station_count"]),
                "mean_temperature": _mean_or_none(row["mean_temperature"]),
                "temperature_sample_count": int(row["temperature_sample_count"]),
                "temperature_station_count": int(row["temperature_station_count"]),
            }
        )

    salinity_rows = selected["Salnty"].notna()
    temperature_rows = selected["T_degC"].notna()
    return {
        "track_latitude": track_latitude,
        "year": selected_year,
        "month": month,
        "available_years": available_years,
        "available_months": available_months,
        "available_periods": available_periods,
        "observation_count": int(len(selected)),
        "salinity_observation_count": int(salinity_rows.sum()),
        "station_count": int(
            selected.loc[salinity_rows, ["lat", "long"]].drop_duplicates().shape[0]
        ),
        "temperature_observation_count": int(temperature_rows.sum()),
        "temperature_station_count": int(
            selected.loc[temperature_rows, ["lat", "long"]].drop_duplicates().shape[0]
        ),
        "max_sample_depth_m": round(float(selected["Depthm"].max()), 1),
        "salinity_range": _range_or_none(selected["Salnty"]),
        "temperature_range": _range_or_none(selected["T_degC"]),
        "latitude_tolerance_degrees": LATITUDE_TOLERANCE,
        "longitude_bin_width_degrees": LONGITUDE_BIN_WIDTH,
        "depth_bands": list(DEPTH_BANDS),
        "columns": columns,
        "cells": cells,
        "interpolation": "none",
    }


def get_salinity_section(
    track_latitude: int,
    year: int | None = None,
    month: int | None = None,
) -> dict[str, object]:
    if track_latitude not in range(40, 48):
        raise ValueError("Track latitude must be between 40 and 47 degrees.")
    return build_salinity_section(
        _load_salinity_data(),
        track_latitude,
        year,
        month,
        _load_track_elevations(track_latitude),
    )
