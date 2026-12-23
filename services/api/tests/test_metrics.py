from app.metrics import install_metrics
from fastapi import FastAPI
from fastapi.testclient import TestClient


def _client():
    app = FastAPI()
    install_metrics(app)

    @app.get("/api/item/{item_id}")
    def item(item_id: int):
        return {"id": item_id}

    return TestClient(app)


def test_metrics_compte_les_requetes_par_route():
    c = _client()
    c.get("/api/item/1")
    c.get("/api/item/2")
    body = c.get("/metrics").text
    assert 'route="/api/item/{item_id}"' in body
    assert 'status="200"' in body
    assert "/api/item/1" not in body  # pas une série par valeur


def test_metrics_ne_se_compte_pas_lui_meme():
    c = _client()
    c.get("/metrics")
    assert 'route="/metrics"' not in c.get("/metrics").text


def test_route_inconnue_regroupee():
    c = _client()
    c.get("/nimporte/quoi")
    assert 'route="inconnue"' in c.get("/metrics").text
