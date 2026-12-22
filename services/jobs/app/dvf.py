"""Prix de l'immobilier (DVF, base geo-dvf) : ventes de maisons et d'appartements du Nord (59)."""

from __future__ import annotations

import csv
import gzip
import io
import logging
from collections import Counter
from collections.abc import Iterable, Iterator

import httpx

log = logging.getLogger("jobs.dvf")

URL = "https://files.data.gouv.fr/geo-dvf/latest/csv/{year}/departements/{dept}.csv.gz"
BATI = {"Maison", "Appartement"}
# Hors de cette plage, c'est presque toujours une erreur de saisie (vente à 1 euro, garage compté en bâti...).
MIN_M2, MAX_M2 = 300.0, 20000.0

DDL = """
CREATE TABLE IF NOT EXISTS dvf_sales (
    id_mutation text PRIMARY KEY,
    sold_on     date NOT NULL,
    price       numeric NOT NULL,
    surface_m2  numeric NOT NULL,
    price_m2    numeric NOT NULL,
    type_local  text NOT NULL,
    commune     text,
    geom        geometry(Point, 4326) NOT NULL
);
CREATE INDEX IF NOT EXISTS dvf_sales_geom_idx ON dvf_sales USING gist (geom);
"""

UPSERT = """
INSERT INTO dvf_sales (id_mutation, sold_on, price, surface_m2, price_m2, type_local, commune, geom)
VALUES (%s, %s, %s, %s, %s, %s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326))
ON CONFLICT (id_mutation) DO UPDATE SET
    sold_on = EXCLUDED.sold_on, price = EXCLUDED.price, surface_m2 = EXCLUDED.surface_m2,
    price_m2 = EXCLUDED.price_m2, type_local = EXCLUDED.type_local, commune = EXCLUDED.commune,
    geom = EXCLUDED.geom
"""


def _float(value: str | None) -> float | None:
    try:
        return float(value) if value not in (None, "") else None
    except ValueError:
        return None


def parse_rows(rows: Iterable[dict]) -> Iterator[tuple]:
    """Ventes valides : une seule pièce bâtie par vente (sinon le prix couvre plusieurs biens)."""
    rows = list(rows)
    built = Counter(r["id_mutation"] for r in rows if r.get("type_local"))
    for r in rows:
        if r.get("nature_mutation") != "Vente" or r.get("type_local") not in BATI:
            continue
        if built[r["id_mutation"]] != 1:
            continue
        price, surface = _float(r.get("valeur_fonciere")), _float(r.get("surface_reelle_bati"))
        lon, lat = _float(r.get("longitude")), _float(r.get("latitude"))
        if not price or not surface or lon is None or lat is None:
            continue
        per_m2 = price / surface
        if not MIN_M2 <= per_m2 <= MAX_M2:
            continue
        yield (
            r["id_mutation"], r["date_mutation"], price, surface, round(per_m2, 2),
            r["type_local"], r.get("nom_commune"), lon, lat,
        )


def download(year: int, dept: str, client: httpx.Client | None = None) -> list[dict]:
    c = client or httpx.Client(timeout=120, follow_redirects=True)
    resp = c.get(URL.format(year=year, dept=dept))
    resp.raise_for_status()
    text = io.TextIOWrapper(io.BytesIO(gzip.decompress(resp.content)), encoding="utf-8")
    return list(csv.DictReader(text))


def run(conn, years: list[int], dept: str = "59", client: httpx.Client | None = None) -> int:
    with conn.cursor() as cur:
        cur.execute(DDL)
    conn.commit()
    total = 0
    for year in years:
        batch = list(parse_rows(download(year, dept, client)))
        with conn.cursor() as cur:
            cur.executemany(UPSERT, batch)
        conn.commit()
        log.info("DVF %s département %s : %d ventes retenues", year, dept, len(batch))
        total += len(batch)
    return total
