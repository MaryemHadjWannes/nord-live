"""Risques naturels et technologiques d'un lieu, via l'API Géorisques (GASPAR)."""

from __future__ import annotations

import httpx

from .cache import TTLCache

URL = "https://georisques.gouv.fr/api/v1/gaspar/risques"

_cache = TTLCache(ttl_s=24 * 3600)


def parse_risks(payload: dict) -> list[str]:
    """Libellés des risques, sans doublon. Renvoie [] si le format n'est pas celui attendu."""
    labels: list[str] = []
    for commune in payload.get("data") or []:
        for risk in commune.get("risques_detail") or []:
            label = risk.get("libelle_risque_long")
            if label and label not in labels:
                labels.append(label)
    return labels


def fetch_risks(lat: float, lon: float, client: httpx.Client | None = None, radius_m: int = 1000) -> list[str]:
    # Coordonnées arrondies (~100 m) : même clé de cache pour des clics voisins.
    key = (round(lat, 3), round(lon, 3))

    def call() -> list[str]:
        c = client or httpx.Client(timeout=8)
        resp = c.get(URL, params={"latlon": f"{lon},{lat}", "rayon": radius_m})
        resp.raise_for_status()
        return parse_risks(resp.json())

    return _cache.get_or_set(key, call)
