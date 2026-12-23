"""Étude d'une adresse : ce qu'il y a autour (transports, écoles, crèches, santé, commerces, entreprises).

Sources publiques, appelées à la demande et mises en cache :
- OpenStreetMap (Overpass) : transports, parkings, crèches, santé, commerces
- Annuaire de l'éducation (data.education.gouv.fr) : écoles, collèges, lycées
- API Recherche d'entreprises (SIRENE) : entreprises autour

Les distances sont à vol d'oiseau. Le temps à pied est une estimation : distance x 1,3 (détours)
divisée par 80 m/min.
"""

from __future__ import annotations

import math

import httpx

from .cache import TTLCache
from .nearby import gather

OVERPASS_URLS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
EDU_URL = "https://data.education.gouv.fr/api/explore/v2.1/catalog/datasets/fr-en-annuaire-education/records"
SIRENE_URL = "https://recherche-entreprises.api.gouv.fr/near_point"

WALK_M_PER_MIN = 80
DETOUR = 1.3
STATUS_MAX_WALK_MIN = {"good": 5, "ok": 10, "far": 15}  # au-delà : "none"

# Combien d'éléments garder par type, les plus proches d'abord
KEEP = {"metro": 8, "tram": 8, "train": 4, "bus": 12, "parking": 8, "pharmacie": 8, "hopital": 5, "medecin": 10,
        "supermarche": 8, "boulangerie": 8, "marche": 4, "proximite": 8, "creche": 15}

LABELS = {
    "metro": "Métro", "tram": "Tram", "train": "Gare", "bus": "Arrêt de bus", "parking": "Parking",
    "maternelle": "Maternelle", "primaire": "École élémentaire", "college": "Collège", "lycee": "Lycée",
    "creche": "Crèche", "pharmacie": "Pharmacie", "hopital": "Hôpital / clinique", "medecin": "Médecin",
    "supermarche": "Supermarché", "boulangerie": "Boulangerie", "marche": "Marché",
    "proximite": "Commerce de proximité",
    "entreprise": "Entreprise",
}
CATEGORIES = [
    ("transport", "Transports", ["metro", "tram", "train", "bus", "parking"]),
    ("schools", "Écoles", ["maternelle", "primaire", "college", "lycee"]),
    ("childcare", "Crèches", ["creche"]),
    ("health", "Santé", ["pharmacie", "hopital", "medecin"]),
    ("shops", "Commerces", ["supermarche", "boulangerie", "marche", "proximite"]),
    ("jobs", "Entreprises", ["entreprise"]),
]
# Pour les transports, le statut ne tient compte que des modes lourds (un bus passe partout)
STATUS_KINDS = {"transport": {"metro", "tram", "train"}}

SECTIONS = {
    "A": "Agriculture", "B": "Industries extractives", "C": "Industrie", "D": "Énergie", "E": "Eau, déchets",
    "F": "Construction", "G": "Commerce", "H": "Transports, logistique", "I": "Hébergement, restauration",
    "J": "Information, communication", "K": "Finance, assurance", "L": "Immobilier",
    "M": "Services spécialisés, scientifiques", "N": "Services administratifs", "O": "Administration publique",
    "P": "Enseignement", "Q": "Santé, action sociale", "R": "Arts, loisirs", "S": "Autres services",
}
EFFECTIF = {
    "01": "1-2 salariés", "02": "3-5 salariés", "03": "6-9 salariés", "11": "10-19 salariés", "12": "20-49 salariés",
    "21": "50-99 salariés", "22": "100-199 salariés", "31": "200-249 salariés", "32": "250-499 salariés",
    "41": "500-999 salariés", "42": "1 000-1 999 salariés", "51": "2 000-4 999 salariés",
    "52": "5 000-9 999 salariés", "53": "10 000 salariés et plus",
}

_cache = TTLCache(ttl_s=6 * 3600, max_items=256)


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distance à vol d'oiseau (haversine), en mètres."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(a))


def walk_min(dist_m: float) -> int:
    return max(1, math.ceil(dist_m * DETOUR / WALK_M_PER_MIN))


# ---------- OpenStreetMap ----------

def overpass_query(lat: float, lon: float, radius: int) -> str:
    around = f"(around:{radius},{lat},{lon})"
    selectors = [
        "[railway=subway_entrance]", "[railway=station]", "[railway=halt]", "[railway=tram_stop]", "[highway=bus_stop]",
        "[amenity=parking]", "[amenity=childcare]", "[amenity=pharmacy]", "[amenity=hospital]", "[amenity=clinic]",
        "[amenity=doctors]", "[shop=supermarket]", "[shop=bakery]", "[shop=convenience]", "[amenity=marketplace]",
    ]
    body = "".join(f"nwr{s}{around};" for s in selectors)
    return f"[out:json][timeout:20];({body});out center tags 800;"


def classify_osm(tags: dict) -> str | None:
    is_subway_station = tags.get("railway") == "station" and tags.get("station") == "subway"
    if tags.get("railway") == "subway_entrance" or is_subway_station:
        return "metro"
    if tags.get("railway") == "tram_stop":
        return "tram"
    if tags.get("railway") in ("station", "halt"):
        return None if tags.get("station") in ("light_rail", "subway") and tags.get("train") != "yes" else "train"
    if tags.get("highway") == "bus_stop":
        return "bus"
    amenity, shop = tags.get("amenity"), tags.get("shop")
    if amenity == "parking":
        return "parking" if tags.get("access") in (None, "yes", "public", "permissive") else None
    if amenity == "childcare":
        return "creche"
    if amenity == "pharmacy":
        return "pharmacie"
    if amenity in ("hospital", "clinic"):
        return "hopital"
    if amenity == "doctors":
        return "medecin"
    if amenity == "marketplace":
        return "marche"
    return {"supermarket": "supermarche", "bakery": "boulangerie", "convenience": "proximite"}.get(shop)


def parse_osm(payload: dict, lat: float, lon: float) -> list[dict]:
    items: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for el in payload.get("elements") or []:
        tags = el.get("tags") or {}
        kind = classify_osm(tags)
        point = el if "lat" in el else el.get("center") or {}
        if not kind or "lat" not in point or "lon" not in point:
            continue
        name = tags.get("name") or LABELS[kind]
        # Une station de métro a souvent plusieurs entrées : on ne garde que la plus proche par nom
        key = (kind, name) if kind in ("metro", "tram", "train") else (kind, f"{el.get('type')}{el.get('id')}")
        d = distance_m(lat, lon, point["lat"], point["lon"])
        items.append({"id": f"osm-{el.get('type')}{el.get('id')}", "name": name, "kind": kind,
                      "lat": point["lat"], "lon": point["lon"], "distance_m": round(d), "walk_min": walk_min(d),
                      "_key": key})
    items.sort(key=lambda i: i["distance_m"])
    out = []
    for it in items:
        if it["_key"] in seen:
            continue
        seen.add(it["_key"])
        out.append({k: v for k, v in it.items() if k != "_key"})
    return out


def fetch_osm(lat: float, lon: float, radius: int, client: httpx.Client | None = None) -> list[dict]:
    key = ("osm", round(lat, 3), round(lon, 3), radius)

    def call() -> list[dict]:
        c = client or httpx.Client(timeout=25)
        last: Exception | None = None
        for url in OVERPASS_URLS:
            try:
                resp = c.post(url, data={"data": overpass_query(lat, lon, radius)})
                resp.raise_for_status()
                return parse_osm(resp.json(), lat, lon)
            except Exception as exc:  # on essaie le miroir suivant
                last = exc
        raise last or RuntimeError("Overpass indisponible")

    return _cache.get_or_set(key, call)


# ---------- Écoles ----------

def _truthy(value) -> bool:
    return str(value).strip().lower() in ("1", "true", "oui", "x")


def school_kinds(rec: dict) -> list[str]:
    typ = (rec.get("type_etablissement") or "").lower()
    name = (rec.get("nom_etablissement") or "").lower()
    if typ.startswith("coll"):
        return ["college"]
    if typ.startswith("lyc"):
        return ["lycee"]
    if typ.startswith("ecole") or typ.startswith("école"):
        kinds = []
        if _truthy(rec.get("ecole_maternelle")) or "maternelle" in name:
            kinds.append("maternelle")
        elementary_words = ("élémentaire", "elementaire", "primaire")
        if _truthy(rec.get("ecole_elementaire")) or any(w in name for w in elementary_words):
            kinds.append("primaire")
        return kinds or ["primaire"]
    return []


def parse_schools(payload: dict, lat: float, lon: float) -> list[dict]:
    out: list[dict] = []
    for rec in payload.get("results") or []:
        pos = rec.get("position") or {}
        rlat = rec.get("latitude") or pos.get("lat")
        rlon = rec.get("longitude") or pos.get("lon")
        try:
            rlat, rlon = float(rlat), float(rlon)
        except (TypeError, ValueError):
            continue
        d = distance_m(lat, lon, rlat, rlon)
        status = (rec.get("statut_public_prive") or "").strip()
        for kind in school_kinds(rec):
            out.append({"id": f"edu-{rec.get('identifiant_de_l_etablissement', rec.get('nom_etablissement'))}-{kind}",
                        "name": rec.get("nom_etablissement") or LABELS[kind], "kind": kind, "lat": rlat, "lon": rlon,
                        "distance_m": round(d), "walk_min": walk_min(d),
                        "detail": status or None})
    out.sort(key=lambda i: i["distance_m"])
    return out


def fetch_schools(lat: float, lon: float, radius: int, client: httpx.Client | None = None) -> list[dict]:
    key = ("edu", round(lat, 3), round(lon, 3), radius)

    def call() -> list[dict]:
        c = client or httpx.Client(timeout=15)
        resp = c.get(EDU_URL, params={"where": f"within_distance(position, geom'POINT({lon} {lat})', {radius}m)",
                                      "limit": 100})
        resp.raise_for_status()
        return parse_schools(resp.json(), lat, lon)

    return _cache.get_or_set(key, call)


# ---------- Entreprises ----------

def parse_companies(payload: dict, lat: float, lon: float) -> list[dict]:
    out: list[dict] = []
    for rec in payload.get("results") or []:
        siege = rec.get("siege") or {}
        try:
            rlat, rlon = float(siege.get("latitude")), float(siege.get("longitude"))
        except (TypeError, ValueError):
            continue
        d = distance_m(lat, lon, rlat, rlon)
        section = rec.get("section_activite_principale")
        parts = [SECTIONS.get(section), EFFECTIF.get(rec.get("tranche_effectif_salarie"))]
        name = rec.get("nom_complet") or rec.get("nom_raison_sociale") or "Entreprise"
        out.append({"id": f"siren-{rec.get('siren')}", "name": name, "kind": "entreprise", "lat": rlat, "lon": rlon,
                    "distance_m": round(d), "walk_min": walk_min(d),
                    "detail": " · ".join(p for p in parts if p) or None, "sector": SECTIONS.get(section)})
    out.sort(key=lambda i: i["distance_m"])
    return out


def fetch_companies(lat: float, lon: float, radius: int, client: httpx.Client | None = None) -> list[dict]:
    key = ("siren", round(lat, 3), round(lon, 3), radius)

    def call() -> list[dict]:
        c = client or httpx.Client(timeout=15)
        resp = c.get(SIRENE_URL, params={"lat": lat, "long": lon, "radius": max(radius / 1000, 0.1),
                                         "per_page": 25, "etat_administratif": "A"})
        resp.raise_for_status()
        return parse_companies(resp.json(), lat, lon)

    return _cache.get_or_set(key, call)


# ---------- Assemblage ----------

def status_for(items: list[dict], kinds: set[str] | None) -> tuple[str, int | None]:
    pool = [i for i in items if kinds is None or i["kind"] in kinds]
    if not pool:
        return "none", None
    best = min(i["walk_min"] for i in pool)
    for name, limit in STATUS_KINDS_ORDER:
        if best <= limit:
            return name, best
    return "none", best


STATUS_KINDS_ORDER = sorted(STATUS_MAX_WALK_MIN.items(), key=lambda kv: kv[1])


def build_study(osm: list[dict] | None, schools: list[dict] | None, companies: list[dict] | None) -> dict:
    sources = {"transport": osm, "childcare": osm, "health": osm, "shops": osm, "schools": schools, "jobs": companies}
    cats = []
    for cid, label, kinds in CATEGORIES:
        raw = sources[cid]
        if raw is None:
            cats.append({"id": cid, "label": label, "available": False, "items": [], "counts": {}, "status": "unknown",
                         "nearest_walk_min": None})
            continue
        items: list[dict] = []
        counts: dict[str, int] = {}
        for kind in kinds:
            of_kind = sorted((i for i in raw if i["kind"] == kind), key=lambda i: i["distance_m"])
            counts[kind] = len(of_kind)
            items.extend(of_kind[: KEEP.get(kind, 25)])
        items.sort(key=lambda i: i["distance_m"])
        status, nearest = status_for(items, STATUS_KINDS.get(cid))
        cats.append({"id": cid, "label": label, "available": True, "items": items, "counts": counts,
                     "status": status, "nearest_walk_min": nearest})
    return {"categories": cats, "kinds": LABELS}


def fetch_study(lat: float, lon: float, radius: int = 1000) -> dict:
    results, failed = gather({
        "osm": lambda: fetch_osm(lat, lon, radius),
        "schools": lambda: fetch_schools(lat, lon, radius),
        "companies": lambda: fetch_companies(lat, lon, radius),
    })
    study = build_study(results["osm"], results["schools"], results["companies"])
    return {"center": {"lat": lat, "lon": lon}, "radius_m": radius,
            "walk": {"m_per_min": WALK_M_PER_MIN, "detour": DETOUR}, **study, "partial": failed}
