# Chart Helm nord-live

Déploie producer, consumer, api et web dans le namespace `apps`.
Kafka et PostGIS sont créés avant par Terraform (`infra/terraform`).

```bash
helm install nord-live charts/nord-live -n apps
```

Les valeurs (images, adresse Kafka, base) sont dans `values.yaml`.

Une fois déployé : http://nord-live.localtest.me:8080

## Test local sans registre

```bash
make tf-up        # cluster, Kafka, PostGIS
make k8s-deploy   # construit les images, les charge dans kind, installe le chart
make k8s-url
```

## Images publiées

Le workflow `images` pousse `ghcr.io/maryemhadjwannes/nord-live-<service>` (tags : SHA court, `latest`, version).
Pour que le cluster les télécharge sans identifiants, passer les paquets en **public** dans les réglages GitHub,
sinon créer un `imagePullSecret`.
