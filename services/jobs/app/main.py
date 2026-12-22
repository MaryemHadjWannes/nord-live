"""Point d'entrée des tâches planifiées : python -m app.main <tâche>."""

from __future__ import annotations

import os
import sys

import psycopg

from . import dvf, retention
from .logging_setup import setup_logging

# Une nouvelle tâche = une fonction run(conn) ajoutée ici.
JOBS = {
    "retention": lambda conn: retention.run(conn, int(os.environ.get("RETENTION_DAYS", "14"))),
    "dvf": lambda conn: dvf.run(conn, [int(y) for y in os.environ.get("DVF_YEARS", "2024,2025").split(",")]),
}


def main(argv: list[str]) -> int:
    setup_logging("jobs")
    if len(argv) != 2 or argv[1] not in JOBS:
        print(f"usage: python -m app.main {{{'|'.join(JOBS)}}}", file=sys.stderr)
        return 2
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        JOBS[argv[1]](conn)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
