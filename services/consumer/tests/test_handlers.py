import pytest
from app.handlers import build_dead_letter, statements_for

BIKE = {"station_id": "12", "name": "Gare", "status": "EN SERVICE", "bikes": 7, "docks": 13,
        "lat": 50.63, "lon": 3.06, "observed_at": "2026-12-21T12:00:00+00:00"}


def test_bike_message_gives_upsert_and_history():
    stmts = statements_for("vlille.stations", BIKE)
    assert len(stmts) == 2
    upsert_params = stmts[0][1]
    # ST_MakePoint(lon, lat): l'ordre compte
    assert upsert_params[5:7] == (3.06, 50.63)
    assert stmts[1][1][0] == "12"


def test_weather_and_air_messages():
    w = {"city": "Lille", "lat": 50.63, "lon": 3.06, "observed_at": "2026-12-21T12:00:00+00:00",
         "temperature_c": 6.0}
    assert len(statements_for("weather.current", w)) == 1
    a = {**w, "european_aqi": 30}
    assert len(statements_for("air.current", a)) == 1


def test_river_message_point_order():
    r = {"station_code": "E1", "name": "Deûle", "lat": 50.64, "lon": 3.05,
         "observed_at": "2026-12-21T12:00:00+00:00", "level_mm": 1500}
    params = statements_for("hubeau.levels", r)[0][1]
    assert params[3:5] == (3.05, 50.64)


def test_unknown_topic_raises():
    with pytest.raises(KeyError):
        statements_for("nope", {})


def test_missing_required_field_raises_keyerror():
    with pytest.raises(KeyError):
        statements_for("vlille.stations", {"station_id": "1"})


def test_dead_letter_keeps_raw_payload_and_error():
    env = build_dead_letter("vlille.stations", b'{"station_id": 1', "ValueError('x')")
    assert env["source_topic"] == "vlille.stations"
    assert env["payload"] == '{"station_id": 1'
    assert env["error"] == "ValueError('x')"
    assert env["failed_at"].endswith("+00:00")


def test_dead_letter_handles_empty_and_binary_payloads():
    assert build_dead_letter("t", None, "e")["payload"] is None
    assert build_dead_letter("t", b"\xff\xfe", "e")["payload"] is not None
