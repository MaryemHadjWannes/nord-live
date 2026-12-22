"""Consommateur : lit les topics Kafka et écrit dans PostGIS."""

from __future__ import annotations

import json
import logging
import os
import signal
import sys
import time

import psycopg
from confluent_kafka import Consumer, Producer

from .handlers import DEAD_LETTER_TOPIC, HANDLERS, build_dead_letter, statements_for
from .heartbeat import beat
from .logging_setup import setup_logging
from .metrics import DEAD_LETTERS, MESSAGES, update_lag
from .metrics import start as start_metrics

setup_logging("consumer")
log = logging.getLogger("consumer")

_running = True


def _stop(*_):
    global _running
    _running = False


def connect_db(dsn: str, attempts: int = 30) -> psycopg.Connection:
    for i in range(1, attempts + 1):
        try:
            return psycopg.connect(dsn, autocommit=False)
        except psycopg.OperationalError as exc:
            log.warning("base indisponible (%d/%d): %s", i, attempts, exc)
            time.sleep(2)
    raise RuntimeError("connexion à la base impossible")


def main() -> None:
    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)

    start_metrics()
    dsn = os.environ["DATABASE_URL"]
    consumer = Consumer(
        {
            "bootstrap.servers": os.environ.get("KAFKA_BOOTSTRAP", "kafka:9092"),
            "group.id": "nord-live-consumer",
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
        }
    )
    dead_letters = Producer({"bootstrap.servers": os.environ.get("KAFKA_BOOTSTRAP", "kafka:9092")})
    consumer.subscribe(list(HANDLERS))
    conn = connect_db(dsn)
    log.info("démarrage, topics: %s", ", ".join(HANDLERS))

    while _running:
        beat()
        messages = consumer.consume(num_messages=200, timeout=1.0)
        if not messages:
            continue
        try:
            with conn.cursor() as cur:
                for msg in messages:
                    if msg.error():
                        log.error("erreur Kafka: %s", msg.error())
                        continue
                    try:
                        record = json.loads(msg.value())
                        statements = statements_for(msg.topic(), record)
                    except (TypeError, ValueError, KeyError) as exc:
                        log.warning("message rejeté (%r) topic=%s", exc, msg.topic())
                        envelope = build_dead_letter(msg.topic(), msg.value(), repr(exc))
                        DEAD_LETTERS.labels(msg.topic()).inc()
                        dead_letters.produce(DEAD_LETTER_TOPIC, value=json.dumps(envelope).encode())
                        continue
                    for sql, params in statements:
                        cur.execute(sql, params)
                    MESSAGES.labels(msg.topic()).inc()
            dead_letters.flush(5)
            conn.commit()
            consumer.commit(asynchronous=False)
            update_lag(consumer)
            log.info("%d messages écrits", len(messages))
        except Exception:
            log.exception("échec d'écriture, arrêt pour reprise depuis le dernier offset validé")
            conn.rollback()
            consumer.close()
            sys.exit(1)

    consumer.close()
    conn.close()
    log.info("arrêt")


if __name__ == "__main__":
    main()
