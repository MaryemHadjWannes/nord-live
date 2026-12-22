#!/usr/bin/env bash
# Vérifie que la pile Docker Compose répond : santé, API, page web.
# Usage : scripts/smoke_test.sh   (BASE_URL pour changer l'adresse, http://localhost:8080 par défaut)
set -euo pipefail

BASE="${BASE_URL:-http://localhost:8080}"

wait_for() {
  for _ in $(seq 1 60); do
    if curl -fsS "$1" >/dev/null 2>&1; then return 0; fi
    sleep 2
  done
  echo "Délai dépassé : $1" >&2
  return 1
}

wait_for "$BASE/api/health"

curl -fsS "$BASE/api/bikes" | python3 -c '
import json, sys
d = json.load(sys.stdin)
assert d["type"] == "FeatureCollection", d
print("bikes :", len(d["features"]), "stations")'

curl -fsS "$BASE/api/weather" | python3 -c '
import json, sys
assert isinstance(json.load(sys.stdin), list)
print("weather : ok")'

# Pas de tube vers grep -q : grep quitte tôt et curl échoue avec "Failed writing body" (pipefail).
page="$(curl -fsS "$BASE/")"
grep -q "Nord Live" <<<"$page"
echo "page web : ok"
echo "OK"
