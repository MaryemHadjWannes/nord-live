"""Purge de l'historique des vélos : garde les N derniers jours."""

from __future__ import annotations

import logging

log = logging.getLogger("jobs.retention")

PURGE_SQL = "DELETE FROM bike_history WHERE observed_at < now() - make_interval(days => %s)"


def run(conn, days: int = 14) -> int:
    """Supprime les lignes plus anciennes que `days` jours, renvoie leur nombre."""
    if days < 1:
        raise ValueError("days doit valoir au moins 1")
    with conn.cursor() as cur:
        cur.execute(PURGE_SQL, (days,))
        deleted = cur.rowcount
    conn.commit()
    log.info("historique: %d lignes supprimées (plus de %d jours)", deleted, days)
    return deleted
