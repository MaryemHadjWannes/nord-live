"""Conversion de lignes SQL en GeoJSON."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any


def _jsonable(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


def to_feature(row: dict, lon_key: str = "lon", lat_key: str = "lat") -> dict:
    props = {k: _jsonable(v) for k, v in row.items() if k not in (lon_key, lat_key)}
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [row[lon_key], row[lat_key]]},
        "properties": props,
    }


def feature_collection(rows: list[dict]) -> dict:
    return {"type": "FeatureCollection", "features": [to_feature(r) for r in rows]}


def jsonable_rows(rows: list[dict]) -> list[dict]:
    return [{k: _jsonable(v) for k, v in r.items()} for r in rows]
