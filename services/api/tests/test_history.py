from datetime import UTC, datetime

from app.history import build_series


def test_serie_ignore_les_mesures_vides():
    rows = [
        {"observed_at": datetime(2026, 12, 22, 8, 0, tzinfo=UTC), "bikes": 4},
        {"observed_at": datetime(2026, 12, 22, 8, 5, tzinfo=UTC), "bikes": None},
        {"observed_at": datetime(2026, 12, 22, 8, 10, tzinfo=UTC), "bikes": 0},
    ]
    assert build_series(rows) == [
        {"t": "2026-12-22T08:00:00+00:00", "bikes": 4},
        {"t": "2026-12-22T08:10:00+00:00", "bikes": 0},
    ]


def test_serie_vide():
    assert build_series([]) == []
