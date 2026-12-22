"""Transforme un message Kafka en requêtes SQL (fonctions pures, testables)."""

from __future__ import annotations

import os
from datetime import UTC, datetime

Statement = tuple[str, tuple]

BIKE_UPSERT = """
INSERT INTO bike_stations (station_id, name, status, bikes, docks, geom, observed_at)
VALUES (%s, %s, %s, %s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326), %s)
ON CONFLICT (station_id) DO UPDATE SET
    name = EXCLUDED.name, status = EXCLUDED.status, bikes = EXCLUDED.bikes,
    docks = EXCLUDED.docks, geom = EXCLUDED.geom, observed_at = EXCLUDED.observed_at
"""
BIKE_HISTORY = """
INSERT INTO bike_history (station_id, observed_at, bikes, docks)
VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING
"""
WEATHER_INSERT = """
INSERT INTO weather_obs (city, observed_at, lat, lon, temperature_c, precipitation_mm, wind_kmh, weather_code)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING
"""
AIR_INSERT = """
INSERT INTO air_obs (city, observed_at, lat, lon, european_aqi, pm10, pm2_5, no2, o3)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING
"""
RIVER_INSERT = """
INSERT INTO river_obs (station_code, observed_at, name, geom, level_mm)
VALUES (%s, %s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326), %s) ON CONFLICT DO NOTHING
"""


def _ts(value: str) -> datetime:
    return datetime.fromisoformat(value)


def bike_statements(r: dict) -> list[Statement]:
    ts = _ts(r["observed_at"])
    return [
        (
            BIKE_UPSERT,
            (r["station_id"], r.get("name"), r.get("status"), r.get("bikes"), r.get("docks"),
             r["lon"], r["lat"], ts),
        ),
        (BIKE_HISTORY, (r["station_id"], ts, r.get("bikes"), r.get("docks"))),
    ]


def weather_statements(r: dict) -> list[Statement]:
    return [
        (
            WEATHER_INSERT,
            (r["city"], _ts(r["observed_at"]), r["lat"], r["lon"], r.get("temperature_c"),
             r.get("precipitation_mm"), r.get("wind_kmh"), r.get("weather_code")),
        )
    ]


def air_statements(r: dict) -> list[Statement]:
    return [
        (
            AIR_INSERT,
            (r["city"], _ts(r["observed_at"]), r["lat"], r["lon"], r.get("european_aqi"),
             r.get("pm10"), r.get("pm2_5"), r.get("no2"), r.get("o3")),
        )
    ]


def river_statements(r: dict) -> list[Statement]:
    return [
        (RIVER_INSERT, (r["station_code"], _ts(r["observed_at"]), r.get("name"), r["lon"], r["lat"], r.get("level_mm")))
    ]


HANDLERS = {
    "vlille.stations": bike_statements,
    "weather.current": weather_statements,
    "air.current": air_statements,
    "hubeau.levels": river_statements,
}


def statements_for(topic: str, record: dict) -> list[Statement]:
    handler = HANDLERS.get(topic)
    if handler is None:
        raise KeyError(f"topic inconnu: {topic}")
    return handler(record)


DEAD_LETTER_TOPIC = os.environ.get("DEAD_LETTER_TOPIC", "dead.letter")


def build_dead_letter(topic: str, raw: bytes | None, error: str) -> dict:
    """Enveloppe d'un message rejeté : le contenu brut est gardé pour pouvoir le rejouer."""
    payload = raw.decode("utf-8", errors="replace") if raw is not None else None
    return {
        "source_topic": topic,
        "error": error,
        "payload": payload,
        "failed_at": datetime.now(UTC).isoformat(),
    }
