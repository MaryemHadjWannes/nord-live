"""Métriques Prometheus du producteur, servies sur METRICS_PORT (9100 par défaut)."""

from __future__ import annotations

import os

from prometheus_client import Counter, start_http_server

RECORDS = Counter("nordlive_producer_records_total", "Enregistrements publiés", ["topic"])
FETCH_ERRORS = Counter("nordlive_producer_fetch_errors_total", "Lectures de source échouées", ["source"])
DELIVERY_ERRORS = Counter("nordlive_producer_delivery_errors_total", "Livraisons Kafka échouées", ["topic"])


def start() -> None:
    start_http_server(int(os.environ.get("METRICS_PORT", "9100")))
