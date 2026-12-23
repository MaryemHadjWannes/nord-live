from types import SimpleNamespace

from app import metrics


def test_lag_depuis_la_position():
    assert metrics.lag(0, 100, 90) == 10


def test_lag_position_inconnue_compte_depuis_le_debut():
    assert metrics.lag(20, 100, -1001) == 80


def test_lag_jamais_negatif():
    assert metrics.lag(0, 10, 12) == 0


class FakeConsumer:
    def assignment(self):
        return ["x"]

    def position(self, parts):
        return [SimpleNamespace(topic="air.current", partition=0, offset=7)]

    def get_watermark_offsets(self, tp, timeout, cached):
        return 0, 10


def test_update_lag_renseigne_la_jauge():
    metrics.update_lag(FakeConsumer())
    assert metrics.LAG.labels("air.current", "0")._value.get() == 3


def test_update_lag_avale_les_erreurs():
    class Broken:
        def assignment(self):
            raise RuntimeError("kafka")

    metrics.update_lag(Broken())  # ne doit pas lever
