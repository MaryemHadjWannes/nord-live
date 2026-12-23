"""Fichier "battement de cœur" : Kubernetes vérifie qu'il est récent pour savoir si la boucle tourne."""

from __future__ import annotations

import os
from pathlib import Path


def beat(path: str | None = None) -> None:
    target = Path(path or os.environ.get("HEARTBEAT_FILE", "/tmp/heartbeat"))
    try:
        target.touch()
    except OSError:
        pass  # un disque en lecture seule ne doit pas arrêter le service
