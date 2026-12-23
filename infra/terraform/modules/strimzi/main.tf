terraform {
  required_providers {
    helm = {
      source  = "hashicorp/helm"
      version = "~> 2.17"
    }
  }
}

# L'opérateur surveille son propre namespace (comportement par défaut du chart).
resource "helm_release" "operator" {
  name       = "strimzi"
  namespace  = var.namespace
  repository = "oci://quay.io/strimzi-helm"
  chart      = "strimzi-kafka-operator"
  version    = var.chart_version

  wait    = true
  timeout = 600

  set {
    name  = "resources.requests.memory"
    value = "256Mi"
  }
  set {
    name  = "resources.limits.memory"
    value = "512Mi"
  }
}
