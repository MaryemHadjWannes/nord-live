"""Métriques Prometheus : nombre de requêtes et durée, par route."""

from __future__ import annotations

import time

from fastapi import FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

REQUESTS = Counter(
    "nordlive_http_requests_total", "Requêtes HTTP reçues", ["method", "route", "status"]
)
LATENCY = Histogram(
    "nordlive_http_request_duration_seconds", "Durée des requêtes HTTP", ["route"]
)


def install_metrics(app: FastAPI) -> None:
    @app.middleware("http")
    async def measure(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        # Le modèle de route (/api/bikes) et non l'URL réelle : évite une série par valeur de paramètre.
        route = getattr(request.scope.get("route"), "path", "inconnue")
        if route != "/metrics":
            REQUESTS.labels(request.method, route, str(response.status_code)).inc()
            LATENCY.labels(route).observe(time.perf_counter() - start)
        return response

    @app.get("/metrics", include_in_schema=False)
    def metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
