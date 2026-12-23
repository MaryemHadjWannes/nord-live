from app import sources

VLILLE_SAMPLE = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "id": "vlille_temps_reel.1",
            "geometry": {"type": "Point", "coordinates": [3.0635, 50.6321]},
            "properties": {"ident": 12, "nom": "Gare Lille Flandres", "etat": "EN SERVICE",
                           "nb_velos_dispo": 7, "nb_places_dispo": 13},
        },
        {  # géométrie absente: ignorée
            "type": "Feature", "id": "x", "geometry": None, "properties": {"ident": 99},
        },
        {  # coordonnées hors plage (mauvaise projection): ignorée
            "type": "Feature", "id": "y",
            "geometry": {"type": "Point", "coordinates": [340000.0, 6570000.0]},
            "properties": {"ident": 100},
        },
        {  # anciens noms de champs, valeurs en texte
            "type": "Feature", "id": "z",
            "geometry": {"type": "Point", "coordinates": [3.07, 50.64]},
            "properties": {"ident": "5", "nom": "Station 5", "nbvelosdispo": "0", "nbplacesdispo": "20"},
        },
    ],
}


def test_parse_vlille_keeps_valid_points_only():
    recs = sources.parse_vlille(VLILLE_SAMPLE, observed_at="2026-12-21T12:00:00+00:00")
    assert [r["station_id"] for r in recs] == ["12", "5"]
    first = recs[0]
    assert first["bikes"] == 7 and first["docks"] == 13
    assert (first["lat"], first["lon"]) == (50.6321, 3.0635)
    assert first["observed_at"] == "2026-12-21T12:00:00+00:00"


def test_parse_vlille_accepts_alternative_field_names():
    rec = sources.parse_vlille(VLILLE_SAMPLE)[1]
    assert rec["bikes"] == 0 and rec["docks"] == 20


def test_parse_vlille_empty_payload():
    assert sources.parse_vlille({}) == []


def test_parse_weather():
    payload = {"current": {"time": "2026-12-21T12:00", "temperature_2m": 6.4,
                           "precipitation": 0.2, "wind_speed_10m": 18.0, "weather_code": 61}}
    rec = sources.parse_weather("Lille", 50.63, 3.06, payload)
    assert rec["temperature_c"] == 6.4
    assert rec["weather_code"] == 61
    assert rec["observed_at"] == "2026-12-21T12:00:00+00:00"


def test_parse_weather_without_current():
    assert sources.parse_weather("Lille", 50.63, 3.06, {}) is None


def test_parse_air():
    payload = {"current": {"time": "2026-12-21T12:00", "european_aqi": 34, "pm10": 12.5,
                           "pm2_5": 7.1, "nitrogen_dioxide": 20.0, "ozone": 40.2}}
    rec = sources.parse_air("Lille", 50.63, 3.06, payload)
    assert rec["european_aqi"] == 34.0
    assert rec["no2"] == 20.0 and rec["o3"] == 40.2


def test_hubeau_latest_value_per_station():
    stations = sources.parse_hubeau_stations(
        {"data": [
            {"code_station": "E1", "libelle_station": "La Deûle à Lille",
             "latitude_station": 50.64, "longitude_station": 3.05},
            {"code_station": "E2", "libelle_station": "Sans coordonnées"},
        ]}
    )
    assert list(stations) == ["E1"]
    obs = {"data": [
        {"code_station": "E1", "date_obs": "2026-12-21T11:50:00Z", "resultat_obs": 1520},
        {"code_station": "E1", "date_obs": "2026-12-21T11:40:00Z", "resultat_obs": 1500},
        {"code_station": "E3", "date_obs": "2026-12-21T11:50:00Z", "resultat_obs": 10},
    ]}
    recs = sources.parse_hubeau_observations(obs, stations)
    assert len(recs) == 1
    assert recs[0]["level_mm"] == 1520.0
    assert recs[0]["name"] == "La Deûle à Lille"


def test_config_empty_vlille_url_falls_back_to_default(monkeypatch):
    monkeypatch.setenv("VLILLE_URL", "")
    assert sources.Config.from_env().vlille_url == sources.DEFAULT_VLILLE_URL


def test_missing_vlille_fields_all_present():
    assert sources.missing_vlille_fields(VLILLE_SAMPLE) == []


def test_missing_vlille_fields_reports_unknown_schema():
    payload = {"features": [{"properties": {"ident": 1, "nom": "A", "etat": "ok", "velos": 3}}]}
    assert sources.missing_vlille_fields(payload) == ["bikes", "docks"]


def test_missing_vlille_fields_empty_payload():
    assert sources.missing_vlille_fields({}) == list(sources.VLILLE_FIELDS)
