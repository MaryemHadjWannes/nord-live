import httpx
import pytest
from app import georisques
from app.cache import TTLCache

SAMPLE = {
    "data": [
        {
            "libelle_commune": "Lille",
            "risques_detail": [
                {"num_risque": "13", "libelle_risque_long": "Inondation"},
                {"num_risque": "14", "libelle_risque_long": "Mouvement de terrain"},
            ],
        },
        {"risques_detail": [{"libelle_risque_long": "Inondation"}]},
    ]
}


def test_parse_risks_sans_doublon():
    assert georisques.parse_risks(SAMPLE) == ["Inondation", "Mouvement de terrain"]


@pytest.mark.parametrize("payload", [{}, {"data": None}, {"data": [{}]}, {"data": [{"risques_detail": [{}]}]}])
def test_parse_risks_format_inattendu(payload):
    assert georisques.parse_risks(payload) == []


def test_fetch_risks_envoie_lon_lat_et_met_en_cache():
    georisques._cache = TTLCache(ttl_s=60)
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, json=SAMPLE)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert georisques.fetch_risks(50.6292, 3.0573, client) == ["Inondation", "Mouvement de terrain"]
    georisques.fetch_risks(50.6293, 3.0574, client)  # même zone arrondie
    assert len(calls) == 1
    assert calls[0].url.params["latlon"] == "3.0573,50.6292"


def test_fetch_risks_erreur_http_levee_et_non_cachee():
    georisques._cache = TTLCache(ttl_s=60)
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(503)))
    with pytest.raises(httpx.HTTPStatusError):
        georisques.fetch_risks(50.0, 3.0, client)
    assert georisques._cache._data == {}


def test_ttl_cache_expire():
    t = [0.0]
    c = TTLCache(ttl_s=10, clock=lambda: t[0])
    assert c.get_or_set("k", lambda: 1) == 1
    t[0] = 5
    assert c.get_or_set("k", lambda: 2) == 1
    t[0] = 11
    assert c.get_or_set("k", lambda: 3) == 3
