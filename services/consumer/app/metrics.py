"""Métriques Prometheus du consommateur, servies sur METRICS_PORT (9100 par défaut)."""

from __future__ import annotations

import logging
import os

from prometheus_client import Counter, Gauge, start_http_server

log = logging.getLogger("consumer")

MESSAGES = Counter("nordlive_consumer_messages_total", "Messages écrits en base", ["topic"])
DEAD_LETTERS = Counter("nordlive_consumer_dead_letters_total", "Messages envoyés en dead letter", ["topic"])
LAG = Gauge("nordlive_consumer_lag", "Messages en retard sur la fin du topic", ["topic", "partition"])


def start() -> None:
    start_http_server(int(os.environ.get("METRICS_PORT", "9100")))


def lag(low: int, high: int, position: int) -> int:
    """Retard d'une partition. Une position négative (inconnue) compte depuis le début."""
    start = position if position >= 0 else low
    return max(high - start, 0)


def update_lag(consumer) -> None:
    """Met à jour la jauge de retard pour les partitions assignées ; ne doit jamais gêner la boucle."""
    try:
        for tp in consumer.position(consumer.assignment()):
            low, high = consumer.get_watermark_offsets(tp, timeout=2, cached=True)
            LAG.labels(tp.topic, str(tp.partition)).set(lag(low, high, tp.offset))
    except Exception:  # mesure facultative
        log.debug("retard non mesuré", exc_info=True)
