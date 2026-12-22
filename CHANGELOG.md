# Changelog

## 1.0.0 - 2026-12-22

Première version complète : du flux de données au cluster, avec supervision.

### Fiabilité
- Producteur : requêtes avec nouvelles tentatives, noms de champs V'Lille vérifiables (`make check-sources`).
- Consommateur : messages invalides envoyés dans le topic `dead.letter`.
- API : `/api/health` indique la fraîcheur de chaque source. Journaux JSON dans les trois services.

### CI/CD
- Cache Docker, seuil de couverture, pre-commit, Dependabot, hadolint, Trivy.
- Test de bout en bout (`make smoke`) dans la CI.
- Images publiées sur GHCR à chaque fusion sur `main`.

### Infrastructure
- Terraform : cluster kind, namespaces et quotas, Strimzi, Kafka KRaft et topics, PostGIS, Argo CD,
  Prometheus et Grafana, Ingress nginx. Contrôles `fmt`, `validate`, `tflint`, `checkov` en CI.
- Chart Helm : producer, consumer, api, web, sondes, limites, Ingress, CronJobs (purge, DVF).
- Argo CD suit `charts/nord-live` sur `main`.

### Supervision
- `/metrics` sur l'API, métriques du producteur et du consommateur (dont le retard Kafka).
- Dashboard Grafana et trois alertes.

### Données et carte
- Géorisques (risques), VigiEau (restrictions d'eau), DVF (prix médian au m2).
- `/api/nearby` enrichi, une source en échec n'empêche pas la réponse (`partial`).
- Couches activables, courbe des vélos sur 24 h.
