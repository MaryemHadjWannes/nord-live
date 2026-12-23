"""Historique des vélos d'une station."""

from __future__ import annotations

from datetime import datetime

HISTORY_SQL = """
    SELECT observed_at, bikes FROM bike_history
    WHERE station_id = %(station_id)s AND observed_at > now() - make_interval(hours => %(hours)s)
    ORDER BY observed_at
"""


def build_series(rows: list[dict]) -> list[dict]:
    """Points {t, bikes} triés ; les mesures sans nombre de vélos sont ignorées."""
    series = []
    for r in rows:
        if r.get("bikes") is None:
            continue
        t = r["observed_at"]
        series.append({"t": t.isoformat() if isinstance(t, datetime) else str(t), "bikes": int(r["bikes"])})
    return series
