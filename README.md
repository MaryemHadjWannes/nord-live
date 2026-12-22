# Nord Live

Carte du Nord (Hauts-de-France) alimentée en continu par des données publiques.
Les flux passent par Kafka, sont stockés dans PostGIS, puis affichés sur une carte.
Projet portfolio DevOps : conteneurs, streaming, CI, puis Terraform et Kubernetes.

## Architecture

![Le chemin d'une donnée](docs/diagrams/architecture.svg)

## Diagrammes

**Recherche d'une adresse** : qui parle à qui quand on tape une adresse dans la carte.

![Recherche d'une adresse](docs/diagrams/recherche-adresse.svg)

**Modèle de données** : tables PostGIS et vues.

![Modèle de données](docs/diagrams/modele-donnees.svg)

**Du code au déploiement** : le pipeline en place et la suite prévue.

![Du code au déploiement](docs/diagrams/ci-cd.svg)

Les SVG sont générés par `tools/diagrams` (`npm install && npm run build`).

## Démarrage rapide

Prérequis : Docker.

```bash
make up        # construit et lance tout
make logs      # suit producer, consumer et api
make test      # tests unitaires et couverture (pip install -r requirements-dev.txt)
make smoke     # vérifie que la pile lancée répond (santé, API, page web)
make down      # arrête (make reset supprime aussi les données)
```

Carte : http://localhost:8080

Contrôles avant chaque commit : `pip install pre-commit && pre-commit install` (ruff, fins de ligne, YAML). La CI lance les mêmes.

Au bout de 1 à 2 minutes, les stations V'Lille apparaissent. Tape une adresse dans la barre de
recherche pour voir la météo, l'air et les stations à moins de 500 m.

## Données

| Donnée | Source | Rythme | Topic Kafka |
|---|---|---|---|
| Vélos V'Lille | Open data MEL / Ilévia (WFS, licence ouverte) | 60 s | `vlille.stations` |
| Météo, 6 villes du Nord | Open-Meteo | 10 min | `weather.current` |
| Qualité de l'air, 6 villes | Open-Meteo Air Quality (modélisé, pas des stations) | 30 min | `air.current` |
| Niveaux des cours d'eau | Hub'Eau Hydrométrie (désactivé par défaut) | 15 min | `hubeau.levels` |
| Messages rejetés (invalides) | Consommateur | à la volée | `dead.letter` |
| Adresses | Base Adresse Nationale (depuis le navigateur) | à la demande | |
| Fond de carte | IGN Géoplateforme (Plan IGN) | | |

Hub'Eau : `ENABLE_HUBEAU=true make up` pour l'activer.

### À vérifier au premier lancement

Les URLs et noms de champs ont été écrits d'après la documentation publique, mais n'ont pas pu être
testés en direct pendant le développement.

- **V'Lille** : lance `make check-sources`. Le script affiche les champs reçus et ceux qui manquent.
  Si besoin, ajoute les noms réels dans `VLILLE_FIELDS` (`services/producer/app/sources.py`). Le
  producteur écrit aussi un avertissement dans les logs si les champs ne sont pas reconnus.
- **Hub'Eau** : les filtres `code_departement` et `en_service` de l'API stations sont à confirmer.

## Structure

```
db/init.sql              schéma PostGIS
services/producer/       lecture des API, publication Kafka
services/consumer/       Kafka vers PostGIS
services/api/            API JSON / GeoJSON
services/web/            carte (nginx + MapLibre)
infra/                   Terraform (étape 3)
docs/diagrams/           schémas SVG
tools/diagrams/          générateur des schémas (Node + roughjs)
.github/workflows/       CI : lint, tests, build Docker
```

## Feuille de route

1. Base du dépôt, Docker Compose, CI (fait)
2. Producteurs, consommateur, API, carte (fait)
3. Terraform : cluster kind local, Kafka (Strimzi), PostGIS, déploiement
4. CI/CD complète : scan Trivy, `terraform plan`, images vers GHCR
5. Argo CD (GitOps), Prometheus et Grafana, alertes
6. Couches statiques : DVF (prix), Géorisques (inondation), VigiEau (sécheresse)

## Licences des données

Open data sous Licence Ouverte (Etalab) ou ODbL selon la source. Citer : MEL / Ilévia, Open-Meteo,
Hub'Eau, IGN, Base Adresse Nationale.
