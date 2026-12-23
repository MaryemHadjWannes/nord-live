#!/usr/bin/env python3
"""Vérifie en direct que les sources publiques répondent comme le code l'attend.

Usage : python3 scripts/check_sources.py        (aucune dépendance, Python 3.10+)
Code de sortie 1 si une source est inaccessible ou si des champs manquent.
"""

import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services" / "producer"))
from app import sources  # noqa: E402


def get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "nord-live/check-sources"})
    with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310
        return json.load(resp)


def check_vlille() -> bool:
    payload = get_json(sources.DEFAULT_VLILLE_URL)
    features = payload.get("features") or []
    missing = sources.missing_vlille_fields(payload)
    keys = sorted((features[0].get("properties") or {}) if features else [])
    print(f"V'Lille : {len(features)} stations, champs reçus : {keys}")
    if missing:
        print(f"  KO : champs non reconnus {missing} (à ajouter dans VLILLE_FIELDS)")
        return False
    print(f"  OK : {len(sources.parse_vlille(payload))} stations valides")
    return True


def check_open_meteo() -> bool:
    lat, lon = sources.CITIES["Lille"]
    ok = True
    for name, url, parse in (
        ("Météo", sources.OPEN_METEO_URL, sources.parse_weather),
        ("Air", sources.OPEN_METEO_AIR_URL, sources.parse_air),
    ):
        current = (
            "temperature_2m,precipitation,wind_speed_10m,weather_code"
            if name == "Météo"
            else "european_aqi,pm10,pm2_5,nitrogen_dioxide,ozone"
        )
        payload = get_json(f"{url}?latitude={lat}&longitude={lon}&current={current}&timezone=GMT")
        rec = parse(name, lat, lon, payload)
        print(f"{name} : {'OK' if rec else 'KO'} {rec or ''}")
        ok &= rec is not None
    return ok


def check_georisques() -> bool:
    payload = get_json("https://georisques.gouv.fr/api/v1/gaspar/risques?latlon=3.0573,50.6292&rayon=1000")
    data = payload.get("data") or []
    labels = [r.get("libelle_risque_long") for c in data for r in c.get("risques_detail") or []]
    print(f"Géorisques : {len(data)} commune(s), {len(labels)} risque(s)")
    if not labels:
        print("  KO : aucun libellé trouvé, vérifier les champs data / risques_detail / libelle_risque_long")
        return False
    print(f"  OK : {sorted(set(labels))[:4]} ...")
    return True


def check_vigieau() -> bool:
    payload = get_json("https://api.vigieau.gouv.fr/api/zones?lon=3.0573&lat=50.6292&profil=particulier")
    zones = payload.get("zones") if isinstance(payload, dict) else payload
    levels = sorted({z.get("niveauGravite") for z in zones or [] if isinstance(z, dict)} - {None})
    print(f"VigiEau : {len(zones or [])} zone(s), niveaux {levels or 'aucune restriction'}")
    # Une réponse vide est normale hors sécheresse ; seule une réponse sans structure est suspecte.
    if zones is None:
        print("  KO : ni liste ni champ zones dans la réponse")
        return False
    print("  OK")
    return True


def main() -> int:
    results = []
    for check in (check_vlille, check_open_meteo, check_georisques, check_vigieau):
        try:
            results.append(check())
        except Exception as exc:  # noqa: BLE001
            print(f"{check.__name__} : erreur {exc}")
            results.append(False)
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
