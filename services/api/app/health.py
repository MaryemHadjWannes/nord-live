"""Santé des données : l'API répond-elle, et les sources sont-elles à jour ?"""

from __future__ import annotations

from datetime import datetime

# Âge maximal toléré, en secondes (environ 5 fois l'intervalle de collecte).
MAX_AGE_S = {"bikes": 300, "weather": 3600, "air": 9000}


def source_status(last: datetime | None, now: datetime, max_age_s: int) -> dict:
    if last is None:
        return {"status": "empty", "age_s": None}
    age = (now - last).total_seconds()
    return {"status": "ok" if age <= max_age_s else "stale", "age_s": round(age)}


def overall(sources: dict[str, dict]) -> str:
    return "ok" if all(s["status"] == "ok" for s in sources.values()) else "degraded"


def build_report(row: dict) -> dict:
    """row : dernières dates par source (bikes, weather, air) et now, issus d'une seule requête."""
    sources = {name: source_status(row[name], row["now"], limit) for name, limit in MAX_AGE_S.items()}
    return {"status": overall(sources), "sources": sources}
