"""API : expose les dernières données en JSON / GeoJSON."""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from . import georisques, study, vigieau
from .geo import feature_collection, jsonable_rows
from .health import build_report
from .history import HISTORY_SQL, build_series
from .logging_setup import setup_logging
from .metrics import install_metrics
from .nearby import gather

setup_logging("api")
log = logging.getLogger("api")

pool = ConnectionPool(os.environ.get("DATABASE_URL", ""), min_size=1, max_size=5, open=False,
                      kwargs={"row_factory": dict_row})


@asynccontextmanager
async def lifespan(_: FastAPI):
    pool.open()
    yield
    pool.close()


app = FastAPI(title="Nord Live API", version="1.0.0", lifespan=lifespan)
install_metrics(app)


def query(sql: str, params: dict | None = None) -> list[dict]:
    with pool.connection() as conn:
        return conn.execute(sql, params or {}).fetchall()


@app.get("/api/health")
def health():
    """Toujours 200 si la base répond ; "status" vaut "degraded" si une source n'est plus à jour."""
    row = query(
        """SELECT (SELECT max(observed_at) FROM bike_stations) AS bikes,
                  (SELECT max(observed_at) FROM weather_obs) AS weather,
                  (SELECT max(observed_at) FROM air_obs) AS air,
                  now() AS now"""
    )[0]
    return build_report(row)


@app.get("/api/bikes")
def bikes():
    rows = query(
        """SELECT station_id, name, status, bikes, docks, observed_at,
                  ST_X(geom) AS lon, ST_Y(geom) AS lat
           FROM bike_stations"""
    )
    return feature_collection(rows)


@app.get("/api/weather")
def weather():
    return jsonable_rows(query("SELECT * FROM weather_latest ORDER BY city"))


@app.get("/api/air")
def air():
    return jsonable_rows(query("SELECT * FROM air_latest ORDER BY city"))


@app.get("/api/rivers")
def rivers():
    rows = query(
        """SELECT station_code, name, level_mm, observed_at,
                  ST_X(geom) AS lon, ST_Y(geom) AS lat
           FROM river_latest WHERE geom IS NOT NULL"""
    )
    return feature_collection(rows)


NEAREST_CITY = """
SELECT * FROM {view}
ORDER BY ST_Distance(
    ST_SetSRID(ST_MakePoint(lon, lat), 4326)::geography,
    ST_SetSRID(ST_MakePoint(%(lon)s, %(lat)s), 4326)::geography)
LIMIT 1
"""


PRICE_SQL = """
    SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY price_m2) AS median_m2, count(*) AS sales
    FROM dvf_sales
    WHERE sold_on > now() - interval '3 years'
      AND ST_DWithin(geom::geography,
                     ST_SetSRID(ST_MakePoint(%(lon)s, %(lat)s), 4326)::geography, 1000)
"""


def property_price(params: dict) -> dict | None:
    """Prix médian au m2 des ventes à moins d'1 km sur 3 ans ; None s'il y a moins de 5 ventes."""
    row = query(PRICE_SQL, params)[0]
    if not row["sales"] or row["sales"] < 5:
        return None
    return {"median_m2": round(float(row["median_m2"])), "sales": row["sales"], "radius_m": 1000}


@app.get("/api/bikes/{station_id}/history")
def bike_history(station_id: str, hours: int = Query(24, ge=1, le=72)):
    """Nombre de vélos d'une station sur les dernières heures."""
    rows = query(HISTORY_SQL, {"station_id": station_id, "hours": hours})
    return {"station_id": station_id, "hours": hours, "points": build_series(rows)}


@app.get("/api/risks")
def risks(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180)):
    """Risques connus autour d'un point (source : Géorisques)."""
    try:
        return {"risks": georisques.fetch_risks(lat, lon)}
    except Exception:
        log.warning("Géorisques indisponible", exc_info=True)
        raise HTTPException(status_code=502, detail="source Géorisques indisponible") from None


@app.get("/api/water")
def water(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180)):
    """Niveau de restriction d'eau en vigueur (None = aucune restriction)."""
    try:
        return {"level": vigieau.fetch_level(lat, lon)}
    except Exception:
        log.warning("VigiEau indisponible", exc_info=True)
        raise HTTPException(status_code=502, detail="source VigiEau indisponible") from None


@app.get("/api/study")
def study_route(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    radius: int = Query(1000, ge=200, le=2000),
):
    """Ce qu'il y a autour d'une adresse : transports, écoles, crèches, santé, commerces, entreprises."""
    return study.fetch_study(lat, lon, radius)


@app.get("/api/nearby")
def nearby(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    radius: int = Query(500, ge=50, le=5000),
):
    params = {"lat": lat, "lon": lon, "radius": radius}
    stations = query(
        """SELECT station_id, name, bikes, docks,
                  ST_Distance(geom::geography, p.pt::geography) AS distance_m
           FROM bike_stations, (SELECT ST_SetSRID(ST_MakePoint(%(lon)s, %(lat)s), 4326) AS pt) p
           WHERE ST_DWithin(geom::geography, p.pt::geography, %(radius)s)
           ORDER BY distance_m LIMIT 10""",
        params,
    )
    weather_rows = query(NEAREST_CITY.format(view="weather_latest"), params)
    air_rows = query(NEAREST_CITY.format(view="air_latest"), params)
    extra, failed = gather(
        {
            "risks": lambda: georisques.fetch_risks(lat, lon),
            "water_restriction": lambda: vigieau.fetch_level(lat, lon),
            "property_price": lambda: property_price(params),
        }
    )
    return {
        "bike_stations": jsonable_rows(stations),
        "weather": jsonable_rows(weather_rows)[0] if weather_rows else None,
        "air": jsonable_rows(air_rows)[0] if air_rows else None,
        **extra,
        "partial": failed,  # sources externes ou tables indisponibles, le reste de la réponse reste valable
    }
