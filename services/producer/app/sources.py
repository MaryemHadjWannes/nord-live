"""Lecture des sources publiques et conversion en enregistrements plats.

Les fonctions parse_* sont pures (pas de réseau) pour pouvoir être testées.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from datetime import UTC, datetime

log = logging.getLogger(__name__)

CITIES = {
    "Lille": (50.6292, 3.0573),
    "Roubaix": (50.6942, 3.1746),
    "Tourcoing": (50.7236, 3.1612),
    "Villeneuve-d'Ascq": (50.6233, 3.1450),
    "Dunkerque": (51.0344, 2.3768),
    "Calais": (50.9513, 1.8587),
    "Valenciennes": (50.3591, 3.5236),
    "Maubeuge": (50.2775, 3.9734),
    "Douai": (50.3705, 3.0800),
    "Cambrai": (50.1759, 3.2349),
    "Arras": (50.2910, 2.7775),
    "Lens": (50.4325, 2.8330),
    "Béthune": (50.5300, 2.6400),
    "Saint-Omer": (50.7500, 2.2520),
}

DEFAULT_VLILLE_URL = (
    "https://data.lillemetropole.fr/geoserver/ows"
    "?service=WFS&version=2.0.0&request=GetFeature"
    "&typeName=dsp_ilevia:vlille_temps_reel"
    "&outputFormat=application/json&srsName=EPSG:4326"
)
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
HUBEAU_STATIONS_URL = "https://hubeau.eaufrance.fr/api/v2/hydrometrie/referentiel/stations"
HUBEAU_OBS_URL = "https://hubeau.eaufrance.fr/api/v2/hydrometrie/observations_tr"


@dataclass(frozen=True)
class Config:
    bootstrap: str
    vlille_url: str
    vlille_interval: int
    weather_interval: int
    air_interval: int
    hubeau_interval: int
    enable_hubeau: bool
    hubeau_departement: str
    http_timeout: float = 20.0
    http_retries: int = 3
    http_backoff: float = 1.0

    @classmethod
    def from_env(cls) -> Config:
        env = os.environ
        return cls(
            bootstrap=env.get("KAFKA_BOOTSTRAP", "kafka:9092"),
            vlille_url=env.get("VLILLE_URL") or DEFAULT_VLILLE_URL,
            vlille_interval=int(env.get("VLILLE_INTERVAL", "60")),
            weather_interval=int(env.get("WEATHER_INTERVAL", "600")),
            air_interval=int(env.get("AIR_INTERVAL", "1800")),
            hubeau_interval=int(env.get("HUBEAU_INTERVAL", "900")),
            enable_hubeau=env.get("ENABLE_HUBEAU", "false").lower() == "true",
            hubeau_departement=env.get("HUBEAU_DEPARTEMENT", "59"),
            http_timeout=float(env.get("HTTP_TIMEOUT", "20")),
            http_retries=int(env.get("HTTP_RETRIES", "3")),
            http_backoff=float(env.get("HTTP_BACKOFF", "1.0")),
        )


def utcnow_iso() -> str:
    return datetime.now(UTC).isoformat()


# Noms de champs acceptés pour chaque donnée V'Lille (le premier trouvé gagne).
VLILLE_FIELDS = {
    "id": ("ident", "id", "station_id", "objectid", "code"),
    "name": ("nom", "name", "libelle"),
    "status": ("etat", "status"),
    "bikes": ("nb_velos_dispo", "nbvelosdispo", "velos_disponibles"),
    "docks": ("nb_places_dispo", "nbplacesdispo", "places_disponibles"),
}


def missing_vlille_fields(payload: dict) -> list[str]:
    """Données logiques sans aucun champ reconnu dans la première station du payload."""
    features = payload.get("features") or []
    if not features:
        return list(VLILLE_FIELDS)
    props = features[0].get("properties") or {}
    return [name for name, aliases in VLILLE_FIELDS.items() if not any(a in props for a in aliases)]


def _first(d: dict, *keys):
    for k in keys:
        v = d.get(k)
        if v is not None:
            return v
    return None


def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _float(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _valid_point(lat, lon) -> bool:
    return lat is not None and lon is not None and -90 <= lat <= 90 and -180 <= lon <= 180


def _utc_iso(value: str | None) -> str:
    """Open-Meteo renvoie 'YYYY-MM-DDTHH:MM' en UTC quand timezone=GMT."""
    if not value:
        return utcnow_iso()
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.isoformat()


# --- V'Lille -----------------------------------------------------------------


def parse_vlille(payload: dict, observed_at: str | None = None) -> list[dict]:
    observed_at = observed_at or utcnow_iso()
    out = []
    for f in payload.get("features", []):
        props = f.get("properties") or {}
        geom = f.get("geometry") or {}
        coords = geom.get("coordinates")
        if geom.get("type") != "Point" or not coords or len(coords) < 2:
            continue
        lon, lat = _float(coords[0]), _float(coords[1])
        if not _valid_point(lat, lon):
            continue
        sid = _first(props, *VLILLE_FIELDS["id"]) or f.get("id")
        if sid is None:
            continue
        out.append(
            {
                "station_id": str(sid),
                "name": _first(props, *VLILLE_FIELDS["name"]),
                "status": _first(props, *VLILLE_FIELDS["status"]),
                "bikes": _int(_first(props, *VLILLE_FIELDS["bikes"])),
                "docks": _int(_first(props, *VLILLE_FIELDS["docks"])),
                "lat": lat,
                "lon": lon,
                "observed_at": observed_at,
            }
        )
    return out


def fetch_vlille(session, cfg: Config) -> list[dict]:
    r = session.get(cfg.vlille_url, timeout=cfg.http_timeout)
    r.raise_for_status()
    payload = r.json()
    missing = missing_vlille_fields(payload)
    if missing:
        features = payload.get("features") or []
        keys = sorted((features[0].get("properties") or {}) if features else [])
        log.warning("V'Lille : champs non reconnus %s ; champs reçus : %s", missing, keys)
    return parse_vlille(payload)


# --- Météo -------------------------------------------------------------------


def parse_weather(city: str, lat: float, lon: float, payload: dict) -> dict | None:
    cur = payload.get("current")
    if not cur:
        return None
    return {
        "city": city,
        "lat": lat,
        "lon": lon,
        "observed_at": _utc_iso(cur.get("time")),
        "temperature_c": _float(cur.get("temperature_2m")),
        "precipitation_mm": _float(cur.get("precipitation")),
        "wind_kmh": _float(cur.get("wind_speed_10m")),
        "weather_code": _int(cur.get("weather_code")),
    }


def fetch_weather(session, cfg: Config) -> list[dict]:
    out = []
    for city, (lat, lon) in CITIES.items():
        r = session.get(
            OPEN_METEO_URL,
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,precipitation,wind_speed_10m,weather_code",
                "timezone": "GMT",
            },
            timeout=cfg.http_timeout,
        )
        r.raise_for_status()
        rec = parse_weather(city, lat, lon, r.json())
        if rec:
            out.append(rec)
    return out


# --- Qualité de l'air --------------------------------------------------------


def parse_air(city: str, lat: float, lon: float, payload: dict) -> dict | None:
    cur = payload.get("current")
    if not cur:
        return None
    return {
        "city": city,
        "lat": lat,
        "lon": lon,
        "observed_at": _utc_iso(cur.get("time")),
        "european_aqi": _float(cur.get("european_aqi")),
        "pm10": _float(cur.get("pm10")),
        "pm2_5": _float(cur.get("pm2_5")),
        "no2": _float(cur.get("nitrogen_dioxide")),
        "o3": _float(cur.get("ozone")),
    }


def fetch_air(session, cfg: Config) -> list[dict]:
    out = []
    for city, (lat, lon) in CITIES.items():
        r = session.get(
            OPEN_METEO_AIR_URL,
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "european_aqi,pm10,pm2_5,nitrogen_dioxide,ozone",
                "timezone": "GMT",
            },
            timeout=cfg.http_timeout,
        )
        r.raise_for_status()
        rec = parse_air(city, lat, lon, r.json())
        if rec:
            out.append(rec)
    return out


# --- Hub'Eau (niveaux des cours d'eau) ---------------------------------------


def parse_hubeau_stations(payload: dict) -> dict[str, dict]:
    stations = {}
    for s in payload.get("data", []):
        code = s.get("code_station")
        lat, lon = _float(s.get("latitude_station")), _float(s.get("longitude_station"))
        if code and _valid_point(lat, lon):
            stations[code] = {"name": s.get("libelle_station"), "lat": lat, "lon": lon}
    return stations


def parse_hubeau_observations(payload: dict, stations: dict[str, dict]) -> list[dict]:
    """Garde la mesure la plus récente par station (la liste arrive triée par date décroissante)."""
    seen: dict[str, dict] = {}
    for o in payload.get("data", []):
        code = o.get("code_station")
        if code not in stations or code in seen:
            continue
        level = _float(o.get("resultat_obs"))
        if level is None:
            continue
        st = stations[code]
        seen[code] = {
            "station_code": code,
            "name": st["name"],
            "lat": st["lat"],
            "lon": st["lon"],
            "observed_at": _utc_iso(o.get("date_obs")),
            "level_mm": level,
        }
    return list(seen.values())


class HubeauFetcher:
    """Charge les stations une fois, puis les dernières hauteurs d'eau."""

    def __init__(self) -> None:
        self.stations: dict[str, dict] = {}

    def __call__(self, session, cfg: Config) -> list[dict]:
        if not self.stations:
            r = session.get(
                HUBEAU_STATIONS_URL,
                params={
                    "code_departement": cfg.hubeau_departement,
                    "en_service": 1,
                    "size": 200,
                    "format": "json",
                },
                timeout=cfg.http_timeout,
            )
            r.raise_for_status()
            self.stations = parse_hubeau_stations(r.json())
        if not self.stations:
            return []
        r = session.get(
            HUBEAU_OBS_URL,
            params={
                "code_entite": ",".join(self.stations),
                "grandeur_hydro": "H",
                "size": 1000,
                "sort": "desc",
                "fields": "code_station,date_obs,resultat_obs",
            },
            timeout=cfg.http_timeout,
        )
        r.raise_for_status()
        return parse_hubeau_observations(r.json(), self.stations)
