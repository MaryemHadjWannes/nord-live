from app import study


def el(kind_tags, lat=50.6300, lon=3.0600, typ="node", id_=1, center=False):
    base = {"type": typ, "id": id_, "tags": kind_tags}
    base.update({"center": {"lat": lat, "lon": lon}} if center else {"lat": lat, "lon": lon})
    return base


LAT, LON = 50.6292, 3.0573


def test_distance_connue():
    # Lille -> Roubaix, environ 10 km
    assert 9000 < study.distance_m(50.6292, 3.0573, 50.6942, 3.1746) < 11500
    assert study.distance_m(LAT, LON, LAT, LON) == 0


def test_temps_a_pied_arrondi_au_dessus():
    assert study.walk_min(0) == 1
    assert study.walk_min(385) == 7  # 385 * 1,3 / 80 = 6,26 -> 7
    assert study.walk_min(1000) == 17


def test_classement_osm():
    c = study.classify_osm
    assert c({"railway": "subway_entrance"}) == "metro"
    assert c({"railway": "station", "station": "subway"}) == "metro"
    assert c({"railway": "tram_stop"}) == "tram"
    assert c({"railway": "station"}) == "train"
    assert c({"highway": "bus_stop"}) == "bus"
    assert c({"amenity": "parking", "access": "private"}) is None
    assert c({"amenity": "parking"}) == "parking"
    assert c({"amenity": "pharmacy"}) == "pharmacie"
    assert c({"amenity": "clinic"}) == "hopital"
    assert c({"shop": "bakery"}) == "boulangerie"
    assert c({"shop": "car"}) is None


def test_osm_dedoublonne_les_entrees_de_station_et_garde_le_plus_proche():
    payload = {"elements": [
        el({"railway": "subway_entrance", "name": "Rihour"}, 50.6320, 3.0600, id_=1),
        el({"railway": "subway_entrance", "name": "Rihour"}, 50.6295, 3.0575, id_=2),
        el({"amenity": "pharmacy", "name": "Pharmacie du Centre"}, 50.6300, 3.0580, id_=3),
        el({"amenity": "childcare"}, 50.6290, 3.0570, id_=4, center=True),
        el({"shop": "car"}, id_=5),
    ]}
    items = study.parse_osm(payload, LAT, LON)
    metro = [i for i in items if i["kind"] == "metro"]
    assert len(metro) == 1 and metro[0]["id"] == "osm-node2"
    assert {i["kind"] for i in items} == {"metro", "pharmacie", "creche"}
    assert next(i for i in items if i["kind"] == "creche")["name"] == "Crèche"  # nom absent : libellé du type
    assert items == sorted(items, key=lambda i: i["distance_m"])


def test_ecoles_par_niveau():
    payload = {"results": [
        {"nom_etablissement": "École A", "type_etablissement": "Ecole", "ecole_maternelle": 1, "ecole_elementaire": 1,
         "statut_public_prive": "Public", "latitude": 50.63, "longitude": 3.058},
        {"nom_etablissement": "Collège B", "type_etablissement": "Collège", "statut_public_prive": "Privé",
         "position": {"lat": 50.631, "lon": 3.06}},
        {"nom_etablissement": "Lycée C", "type_etablissement": "Lycée professionnel",
         "latitude": "50.64", "longitude": "3.07"},
        {"nom_etablissement": "Sans position", "type_etablissement": "Collège"},
        {"nom_etablissement": "Autre", "type_etablissement": "Service administratif",
         "latitude": 50.63, "longitude": 3.058},
    ]}
    items = study.parse_schools(payload, LAT, LON)
    kinds = sorted(i["kind"] for i in items)
    assert kinds == ["college", "lycee", "maternelle", "primaire"]
    assert next(i for i in items if i["kind"] == "college")["detail"] == "Privé"


def test_entreprises():
    payload = {"results": [
        {"siren": "123", "nom_complet": "ACME SAS", "section_activite_principale": "J",
         "tranche_effectif_salarie": "21", "siege": {"latitude": "50.630", "longitude": "3.058"}},
        {"siren": "456", "nom_complet": "Sans coordonnées", "siege": {}},
    ]}
    items = study.parse_companies(payload, LAT, LON)
    assert len(items) == 1
    assert items[0]["detail"] == "Information, communication · 50-99 salariés"


def test_statut_selon_le_temps_a_pied():
    near = [{"kind": "metro", "walk_min": 4}]
    assert study.status_for(near, {"metro"}) == ("good", 4)
    assert study.status_for([{"kind": "metro", "walk_min": 9}], None) == ("ok", 9)
    assert study.status_for([{"kind": "metro", "walk_min": 14}], None) == ("far", 14)
    assert study.status_for([{"kind": "metro", "walk_min": 30}], None) == ("none", 30)
    assert study.status_for([], None) == ("none", None)


def test_transport_ignore_le_bus_pour_le_statut():
    osm = [{"id": "b", "name": "Arrêt", "kind": "bus", "distance_m": 50, "walk_min": 1},
           {"id": "m", "name": "Métro", "kind": "metro", "distance_m": 900, "walk_min": 15}]
    cat = study.build_study(osm, [], [])["categories"][0]
    assert cat["status"] == "far" and cat["nearest_walk_min"] == 15
    assert cat["counts"]["bus"] == 1


def test_source_en_panne_est_marquee_indisponible():
    cats = {c["id"]: c for c in study.build_study(None, [], None)["categories"]}
    assert cats["transport"]["available"] is False and cats["transport"]["status"] == "unknown"
    assert cats["schools"]["available"] is True and cats["schools"]["status"] == "none"
    assert cats["jobs"]["available"] is False


def test_limite_du_nombre_d_elements_par_type():
    osm = [{"id": str(i), "name": f"b{i}", "kind": "bus", "distance_m": i, "walk_min": 1} for i in range(40)]
    cat = study.build_study(osm, [], [])["categories"][0]
    assert len(cat["items"]) == study.KEEP["bus"] and cat["counts"]["bus"] == 40
