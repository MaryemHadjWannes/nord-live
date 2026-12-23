"""Restrictions d'eau (sécheresse) en vigueur à un endroit, via l'API VigiEau."""

from __future__ import annotations

import httpx

from .cache import TTLCache

URL = "https://api.vigieau.gouv.fr/api/zones"

# Du moins grave au plus grave.
LEVELS = ["vigilance", "alerte", "alerte_renforcee", "crise"]

_cache = TTLCache(ttl_s=6 * 3600)


def parse_level(payload) -> str | None:
    """Niveau de gravité le plus élevé parmi les zones, ou None s'il n'y a pas de restriction.

    Accepte une liste de zones ou un objet contenant "zones". Un niveau inconnu est ignoré.
    """
    zones = payload.get("zones") if isinstance(payload, dict) else payload
    best = -1
    for zone in zones or []:
        level = zone.get("niveauGravite") if isinstance(zone, dict) else None
        if level in LEVELS:
            best = max(best, LEVELS.index(level))
    return LEVELS[best] if best >= 0 else None


def fetch_level(lat: float, lon: float, client: httpx.Client | None = None) -> str | None:
    key = (round(lat, 2), round(lon, 2))  # les zones sont larges : ~1 km suffit

    def call() -> str | None:
        c = client or httpx.Client(timeout=8)
        resp = c.get(URL, params={"lon": lon, "lat": lat, "profil": "particulier"})
        resp.raise_for_status()
        return parse_level(resp.json())

    return _cache.get_or_set(key, call)
