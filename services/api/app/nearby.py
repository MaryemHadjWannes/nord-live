"""Données complémentaires autour d'un point : chaque source peut échouer sans faire tomber la réponse."""

from __future__ import annotations

import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

log = logging.getLogger("api")


def gather(sources: dict[str, Callable[[], object]]) -> tuple[dict[str, object], list[str]]:
    """Appelle chaque source en parallèle. Renvoie (résultats, noms des sources en échec)."""
    results: dict[str, object] = {}
    failed: list[str] = []
    with ThreadPoolExecutor(max_workers=max(len(sources), 1)) as pool:
        futures = {name: pool.submit(fn) for name, fn in sources.items()}
        for name, future in futures.items():
            try:
                results[name] = future.result()
            except Exception:
                log.warning("source %s indisponible", name, exc_info=True)
                results[name] = None
                failed.append(name)
    return results, sorted(failed)
