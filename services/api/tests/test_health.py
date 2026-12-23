from datetime import UTC, datetime, timedelta

from app.health import MAX_AGE_S, build_report, overall, source_status

NOW = datetime(2026, 12, 21, 12, 0, tzinfo=UTC)


def test_fresh_source_is_ok():
    st = source_status(NOW - timedelta(seconds=30), NOW, 300)
    assert st == {"status": "ok", "age_s": 30}


def test_old_source_is_stale():
    assert source_status(NOW - timedelta(seconds=301), NOW, 300)["status"] == "stale"


def test_missing_source_is_empty():
    assert source_status(None, NOW, 300) == {"status": "empty", "age_s": None}


def test_overall_degraded_if_any_source_not_ok():
    ok = {"status": "ok", "age_s": 1}
    assert overall({"a": ok, "b": ok}) == "ok"
    assert overall({"a": ok, "b": {"status": "stale", "age_s": 999}}) == "degraded"


def test_build_report_covers_every_source():
    row = {"bikes": NOW - timedelta(seconds=10), "weather": NOW - timedelta(hours=5), "air": None, "now": NOW}
    report = build_report(row)
    assert set(report["sources"]) == set(MAX_AGE_S)
    assert report["sources"]["weather"]["status"] == "stale"
    assert report["status"] == "degraded"
