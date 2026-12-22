from app.nearby import gather


def test_toutes_les_sources_repondent():
    results, failed = gather({"a": lambda: 1, "b": lambda: [2]})
    assert results == {"a": 1, "b": [2]}
    assert failed == []


def test_une_source_en_echec_ne_bloque_pas_les_autres():
    def boom():
        raise RuntimeError("panne")

    results, failed = gather({"risks": boom, "water": lambda: "alerte"})
    assert results == {"risks": None, "water": "alerte"}
    assert failed == ["risks"]


def test_aucune_source():
    assert gather({}) == ({}, [])
