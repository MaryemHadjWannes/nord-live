"""Producteur : interroge les sources publiques et publie dans Kafka."""

from __future__ import annotations

import json
import logging
import signal
import time

import requests
from confluent_kafka import Producer

from . import sources

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("producer")

_running = True


def _stop(*_):
    global _running
    _running = False


def _on_delivery(err, msg):
    if err is not None:
        log.error("livraison échouée topic=%s: %s", msg.topic(), err)


def build_jobs(cfg: sources.Config):
    """(nom, topic, champ clé, intervalle en s, fonction de lecture)"""
    jobs = [
        ("vlille", "vlille.stations", "station_id", cfg.vlille_interval, sources.fetch_vlille),
        ("weather", "weather.current", "city", cfg.weather_interval, sources.fetch_weather),
        ("air", "air.current", "city", cfg.air_interval, sources.fetch_air),
    ]
    if cfg.enable_hubeau:
        jobs.append(("hubeau", "hubeau.levels", "station_code", cfg.hubeau_interval, sources.HubeauFetcher()))
    return jobs


def main() -> None:
    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)

    cfg = sources.Config.from_env()
    producer = Producer({"bootstrap.servers": cfg.bootstrap, "client.id": "nord-live-producer"})
    session = requests.Session()
    session.headers["User-Agent"] = "nord-live/0.1 (projet portfolio)"

    jobs = build_jobs(cfg)
    next_run = {name: 0.0 for name, *_ in jobs}
    log.info("démarrage, sources actives: %s", ", ".join(name for name, *_ in jobs))

    while _running:
        now = time.monotonic()
        for name, topic, key_field, interval, fetch in jobs:
            if now < next_run[name]:
                continue
            next_run[name] = now + interval
            try:
                records = fetch(session, cfg)
            except Exception:  # une source en panne ne doit pas arrêter les autres
                log.exception("lecture échouée: %s", name)
                continue
            for rec in records:
                producer.produce(
                    topic,
                    key=str(rec[key_field]),
                    value=json.dumps(rec).encode(),
                    on_delivery=_on_delivery,
                )
            producer.poll(0)
            log.info("%s: %d enregistrements publiés sur %s", name, len(records), topic)
        producer.flush(5)
        time.sleep(1)

    producer.flush(10)
    log.info("arrêt")


if __name__ == "__main__":
    main()
