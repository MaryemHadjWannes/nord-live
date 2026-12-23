# Nord Live

[![ci](https://github.com/MaryemHadjWannes/nord-live/actions/workflows/ci.yml/badge.svg)](https://github.com/MaryemHadjWannes/nord-live/actions/workflows/ci.yml)
[![terraform](https://github.com/MaryemHadjWannes/nord-live/actions/workflows/terraform.yml/badge.svg)](https://github.com/MaryemHadjWannes/nord-live/actions/workflows/terraform.yml)
[![security](https://github.com/MaryemHadjWannes/nord-live/actions/workflows/security.yml/badge.svg)](https://github.com/MaryemHadjWannes/nord-live/actions/workflows/security.yml)
[![images](https://github.com/MaryemHadjWannes/nord-live/actions/workflows/images.yml/badge.svg)](https://github.com/MaryemHadjWannes/nord-live/actions/workflows/images.yml)

Carte du Nord (Hauts-de-France) alimentée en continu par des données publiques.
Les flux passent par Kafka, sont stockés dans PostGIS, puis affichés sur une carte.
Projet portfolio DevOps : conteneurs, streaming, CI/CD, Terraform, Kubernetes, GitOps et supervision.

## Architecture

![Le chemin d'une donnée](docs/diagrams/architecture.svg)

## Diagrammes

**Recherche d'une adresse** : qui parle à qui quand on tape une adresse dans la carte.

![Recherche d'une adresse](docs/diagrams/recherche-adresse.svg)

**Modèle de données** : tables PostGIS et vues.

![Modèle de données](docs/diagrams/modele-donnees.svg)

**Du code au déploiement** : du push à la supervision.

![Du code au déploiement](docs/diagrams/ci-cd.svg)

**Dans le cluster** : ce que Terraform crée et ce qu'Argo CD déploie.

![Dans le cluster](docs/diagrams/kubernetes-gitops.svg)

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

### Sur Kubernetes (kind, sans cloud, sans coût)

Prérequis : Docker, [Terraform](https://developer.hashicorp.com/terraform/install) 1.9+, kind, kubectl, Helm.

```bash
make tf-init && make tf-up   # cluster, Strimzi/Kafka, PostGIS, Argo CD, Prometheus/Grafana
make k8s-deploy              # images locales chargées dans kind, puis chart Helm
make k8s-url                 # http://nord-live.localtest.me:8080
```

Détails : [`infra/terraform`](infra/terraform/README.md) et [`charts/nord-live`](charts/nord-live/README.md).
Argo CD suit la branche `main` : après fusion, les images sont publiées sur GHCR (à passer en public)
et le cluster se synchronise seul.

Au bout de 1 à 2 minutes, les stations V'Lille apparaissent. Tape une adresse dans la barre de
recherche pour voir la météo, l'air, les stations à moins de 500 m, les risques, les restrictions d'eau et le
prix médian de l'immobilier. Un clic sur une station affiche sa courbe sur 24 h.

## Données

| Donnée | Source | Rythme | Topic Kafka |
|---|---|---|---|
| Vélos V'Lille | Open data MEL / Ilévia (WFS, licence ouverte) | 60 s | `vlille.stations` |
| Météo, 6 villes du Nord | Open-Meteo | 10 min | `weather.current` |
| Qualité de l'air, 6 villes | Open-Meteo Air Quality (modélisé, pas des stations) | 30 min | `air.current` |
| Niveaux des cours d'eau | Hub'Eau Hydrométrie (désactivé par défaut) | 15 min | `hubeau.levels` |
| Messages rejetés (invalides) | Consommateur | à la volée | `dead.letter` |
| Risques naturels | Géorisques (API GASPAR, cache 24 h) | à la demande | |
| Restrictions d'eau | VigiEau (cache 6 h) | à la demande | |
| Prix de l'immobilier | DVF (geo-dvf, département 59) | mensuel, job Kubernetes | table `dvf_sales` |
| Adresses | Base Adresse Nationale (depuis le navigateur) | à la demande | |
| Fond de carte | IGN Géoplateforme (Plan IGN) | | |

Hub'Eau : `ENABLE_HUBEAU=true make up` pour l'activer.

### À vérifier au premier lancement

Les URLs et noms de champs ont été écrits d'après la documentation publique, mais n'ont pas pu être
testés en direct pendant le développement.

- **V'Lille** : lance `make check-sources`. Le script affiche les champs reçus et ceux qui manquent.
  Si besoin, ajoute les noms réels dans `VLILLE_FIELDS` (`services/producer/app/sources.py`). Le
  producteur écrit aussi un avertissement dans les logs si les champs ne sont pas reconnus.
- **Géorisques, VigiEau** : `make check-sources` vérifie aussi ces deux API. Le format des réponses a été lu
  dans la documentation, pas testé en direct.
- **DVF** : le fichier geo-dvf n'a pas été téléchargé pendant le développement ; les tests couvrent le filtrage.
- **Hub'Eau** : les filtres `code_departement` et `en_service` de l'API stations sont à confirmer.

## Structure

```
db/init.sql              schéma PostGIS
services/producer/       lecture des API, publication Kafka
services/consumer/       Kafka vers PostGIS
services/api/            API JSON / GeoJSON, /metrics
services/jobs/           tâches planifiées (purge de l'historique, prix DVF)
services/web/            carte (nginx + MapLibre)
infra/terraform/         cluster kind, Strimzi, Kafka, PostGIS, Argo CD, supervision
charts/nord-live/        chart Helm (services, CronJobs, Ingress, dashboard, alertes)
docs/diagrams/           schémas SVG
tools/diagrams/          générateur des schémas (Node + roughjs)
.github/workflows/       CI : contrôles, Terraform, scans, images GHCR
```

## Feuille de route

1. Base du dépôt, Docker Compose, CI (fait)
2. Producteurs, consommateur, API, carte (fait)
3. Terraform : cluster kind, Kafka (Strimzi), PostGIS (fait)
4. Chart Helm, Ingress, CronJobs, images GHCR (fait)
5. Argo CD, Prometheus, Grafana, alertes (fait)
6. Risques, eau, prix, couches de la carte (fait)

Pistes : carte des restrictions d'eau par commune, alertes par e-mail, déploiement sur un cloud gratuit.

## Licences des données

Open data sous Licence Ouverte (Etalab) ou ODbL selon la source. Citer : MEL / Ilévia, Open-Meteo,
Hub'Eau, IGN, Base Adresse Nationale.

## Versions

Une version = un tag `vX.Y.Z` sur `main` : les images GHCR sont taguées et une release GitHub est créée
avec les notes du [CHANGELOG](CHANGELOG.md). Avant de tagger, mettre à jour `version` dans
`charts/nord-live/Chart.yaml` et la section du CHANGELOG.
