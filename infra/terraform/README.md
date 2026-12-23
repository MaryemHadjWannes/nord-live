# Terraform

Infrastructure locale de Nord Live : cluster Kubernetes kind, Kafka, PostGIS, puis Argo CD et la supervision.
La CI (workflow `terraform`) lance fmt, validate, tflint et checkov à chaque changement du dossier.
Tout tourne sur ton Mac, sans compte cloud ni coût.

## Prérequis

Docker, [Terraform](https://developer.hashicorp.com/terraform/install) 1.9 ou plus, [kind](https://kind.sigs.k8s.io/) (le provider le pilote, mais le binaire Docker doit être disponible), `kubectl`.

## Utilisation

```bash
make tf-init   # télécharge les providers
make tf-up     # crée le cluster, puis le reste
make tf-down   # détruit tout
```

`tf-up` fait deux passes : le cluster d'abord (les providers Kubernetes et Helm ont besoin de son kubeconfig),
puis le reste.

## Fichiers

| Fichier | Rôle |
|---|---|
| `versions.tf` | version de Terraform et des providers |
| `providers.tf` | connexion au cluster via le kubeconfig |
| `variables.tf` | paramètres (nom du cluster, chemin du kubeconfig) |
| `main.tf` | assemble les modules |
| `modules/cluster` | cluster kind : 1 control-plane + 1 worker, port 8080 vers l'Ingress |
| `modules/namespaces` | namespaces data, apps, monitoring, argocd + plafonds de ressources |
| `modules/strimzi` | opérateur Strimzi (chart Helm OCI) dans le namespace data |
| `modules/kafka` | cluster Kafka KRaft (1 nœud), node pool et 5 topics dont dead.letter |
| `modules/postgis` | PostGIS en StatefulSet, volume 2Gi, schéma db/init.sql, mot de passe généré, secret `db-credentials` (data et apps) |
| `modules/ingress` | contrôleur ingress-nginx réglé pour kind |
| `modules/argocd` | Argo CD (version légère) et Application qui suit charts/nord-live sur main |
| `modules/monitoring` | kube-prometheus-stack (Prometheus et Grafana, sans Alertmanager) |

L'état est local (`terraform.tfstate`, ignoré par Git). Le fichier `.terraform.lock.hcl` est à committer après
le premier `terraform init`.
