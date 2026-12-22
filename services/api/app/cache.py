"""Petit cache en mémoire avec durée de vie : évite de rappeler une API publique pour la même zone."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any


class TTLCache:
    def __init__(self, ttl_s: float, clock: Callable[[], float] = time.monotonic, max_items: int = 512):
        self.ttl_s = ttl_s
        self.clock = clock
        self.max_items = max_items
        self._data: dict[Any, tuple[float, Any]] = {}

    def get_or_set(self, key: Any, factory: Callable[[], Any]) -> Any:
        now = self.clock()
        hit = self._data.get(key)
        if hit and now - hit[0] < self.ttl_s:
            return hit[1]
        value = factory()  # une exception n'est pas mise en cache
        if len(self._data) >= self.max_items:
            self._data.pop(next(iter(self._data)))
        self._data[key] = (now, value)
        return value
