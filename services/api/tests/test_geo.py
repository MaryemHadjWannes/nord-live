from datetime import UTC, datetime

from app.geo import feature_collection, jsonable_rows


def test_feature_collection_uses_lon_lat_order_and_serializes_dates():
    row = {"station_id": "1", "bikes": 3, "lon": 3.06, "lat": 50.63,
           "observed_at": datetime(2026, 12, 21, 12, 0, tzinfo=UTC)}
    fc = feature_collection([row])
    feat = fc["features"][0]
    assert feat["geometry"]["coordinates"] == [3.06, 50.63]
    assert feat["properties"] == {"station_id": "1", "bikes": 3,
                                  "observed_at": "2026-12-21T12:00:00+00:00"}


def test_jsonable_rows():
    rows = jsonable_rows([{"t": datetime(2026, 1, 1, tzinfo=UTC), "n": 1}])
    assert rows == [{"t": "2026-01-01T00:00:00+00:00", "n": 1}]
