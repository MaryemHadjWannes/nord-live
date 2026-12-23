# Chart Helm nord-live

Déploie producer, consumer, api et web dans le namespace `apps`.
Kafka et PostGIS sont créés avant par Terraform (`infra/terraform`).

```bash
helm install nord-live charts/nord-live -n apps
```

Les valeurs (images, adresse Kafka, base) sont dans `values.yaml`.

Une fois déployé : http://nord-live.localtest.me:8080
