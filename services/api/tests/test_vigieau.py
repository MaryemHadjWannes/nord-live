import httpx
import pytest
from app import vigieau
from app.cache import TTLCache


def test_niveau_le_plus_eleve():
    zones = [{"niveauGravite": "alerte"}, {"niveauGravite": "crise"}, {"niveauGravite": "vigilance"}]
    assert vigieau.parse_level(zones) == "crise"


def test_accepte_un_objet_avec_zones():
    assert vigieau.parse_level({"zones": [{"niveauGravite": "vigilance"}]}) == "vigilance"


@pytest.mark.parametrize("payload", [[], {}, None, [{}], [{"niveauGravite": "inconnu"}], ["x"], {"zones": None}])
def test_aucune_restriction_ou_format_inattendu(payload):
    assert vigieau.parse_level(payload) is None


def test_fetch_level_parametres_et_cache():
    vigieau._cache = TTLCache(ttl_s=60)
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json=[{"niveauGravite": "alerte"}])

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert vigieau.fetch_level(50.63, 3.06, client) == "alerte"
    vigieau.fetch_level(50.631, 3.061, client)
    assert len(calls) == 1
    params = calls[0].url.params
    assert (params["lat"], params["lon"], params["profil"]) == ("50.63", "3.06", "particulier")


def test_erreur_http_levee():
    vigieau._cache = TTLCache(ttl_s=60)
    client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(500)))
    with pytest.raises(httpx.HTTPStatusError):
        vigieau.fetch_level(50.0, 3.0, client)
