import gzip

import httpx
import pytest
from app import dvf

HEADER = (
    "id_mutation,date_mutation,nature_mutation,valeur_fonciere,type_local,"
    "surface_reelle_bati,nom_commune,longitude,latitude"
)


def row(**kw):
    base = {
        "id_mutation": "m1", "date_mutation": "2024-05-01", "nature_mutation": "Vente",
        "valeur_fonciere": "200000", "type_local": "Maison", "surface_reelle_bati": "100",
        "nom_commune": "Lille", "longitude": "3.05", "latitude": "50.63",
    }
    base.update(kw)
    return base


def fake_client(csv_text):
    body = gzip.compress(csv_text.encode())
    return httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, content=body)))


def test_vente_valide():
    out = list(dvf.parse_rows([row()]))
    assert out == [("m1", "2024-05-01", 200000.0, 100.0, 2000.0, "Maison", "Lille", 3.05, 50.63)]


@pytest.mark.parametrize(
    "change",
    [
        {"nature_mutation": "Echange"},
        {"type_local": "Dépendance"},
        {"type_local": ""},
        {"surface_reelle_bati": "0"},
        {"valeur_fonciere": ""},
        {"latitude": ""},
        {"valeur_fonciere": "1000"},  # 10 euros le m2
        {"valeur_fonciere": "9000000"},  # 90 000 euros le m2
    ],
)
def test_lignes_ecartees(change):
    assert list(dvf.parse_rows([row(**change)])) == []


def test_vente_de_plusieurs_biens_ecartee():
    rows = [row(), row(type_local="Appartement")]
    assert list(dvf.parse_rows(rows)) == []


def test_vente_avec_une_dependance_gardee():
    # La dépendance n'a pas de type bâti : seule la maison compte.
    rows = [row(), row(type_local="", surface_reelle_bati="")]
    assert len(list(dvf.parse_rows(rows))) == 1


def test_download_lit_le_csv_gzip():
    csv_text = HEADER + "\nm1,2024-05-01,Vente,200000,Maison,100,Lille,3.05,50.63\n"
    client = fake_client(csv_text)
    rows = dvf.download(2024, "59", client)
    assert rows[0]["nom_commune"] == "Lille"


class Cur:
    def __init__(self):
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, sql):
        self.calls.append("ddl")

    def executemany(self, sql, batch):
        self.calls.append(len(batch))


class Conn:
    def __init__(self):
        self.cur = Cur()
        self.commits = 0

    def cursor(self):
        return self.cur

    def commit(self):
        self.commits += 1


def test_run_cree_la_table_et_charge_chaque_annee():
    csv_text = HEADER + "\nm1,2024-05-01,Vente,200000,Maison,100,Lille,3.05,50.63\n"
    client = fake_client(csv_text)
    conn = Conn()
    assert dvf.run(conn, [2023, 2024], client=client) == 2
    assert conn.cur.calls == ["ddl", 1, 1]
