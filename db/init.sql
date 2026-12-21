CREATE EXTENSION IF NOT EXISTS postgis;

-- V'Lille : dernier état par station + historique
CREATE TABLE IF NOT EXISTS bike_stations (
    station_id  text PRIMARY KEY,
    name        text,
    status      text,
    bikes       integer,
    docks       integer,
    geom        geometry(Point, 4326) NOT NULL,
    observed_at timestamptz NOT NULL
);
CREATE INDEX IF NOT EXISTS bike_stations_geom_idx ON bike_stations USING gist (geom);

CREATE TABLE IF NOT EXISTS bike_history (
    station_id  text NOT NULL,
    observed_at timestamptz NOT NULL,
    bikes       integer,
    docks       integer,
    PRIMARY KEY (station_id, observed_at)
);

-- Météo (Open-Meteo)
CREATE TABLE IF NOT EXISTS weather_obs (
    city            text NOT NULL,
    observed_at     timestamptz NOT NULL,
    lat             double precision NOT NULL,
    lon             double precision NOT NULL,
    temperature_c   real,
    precipitation_mm real,
    wind_kmh        real,
    weather_code    integer,
    PRIMARY KEY (city, observed_at)
);

-- Qualité de l'air (Open-Meteo Air Quality, données modélisées)
CREATE TABLE IF NOT EXISTS air_obs (
    city         text NOT NULL,
    observed_at  timestamptz NOT NULL,
    lat          double precision NOT NULL,
    lon          double precision NOT NULL,
    european_aqi real,
    pm10         real,
    pm2_5        real,
    no2          real,
    o3           real,
    PRIMARY KEY (city, observed_at)
);

-- Niveaux des cours d'eau (Hub'Eau Hydrométrie)
CREATE TABLE IF NOT EXISTS river_obs (
    station_code text NOT NULL,
    observed_at  timestamptz NOT NULL,
    name         text,
    geom         geometry(Point, 4326),
    level_mm     real,
    PRIMARY KEY (station_code, observed_at)
);

CREATE OR REPLACE VIEW weather_latest AS
    SELECT DISTINCT ON (city) *
    FROM weather_obs ORDER BY city, observed_at DESC;

CREATE OR REPLACE VIEW air_latest AS
    SELECT DISTINCT ON (city) *
    FROM air_obs ORDER BY city, observed_at DESC;

CREATE OR REPLACE VIEW river_latest AS
    SELECT DISTINCT ON (station_code) *
    FROM river_obs ORDER BY station_code, observed_at DESC;
