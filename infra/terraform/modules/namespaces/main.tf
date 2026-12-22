terraform {
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.36"
    }
  }
}

locals {
  # Un namespace par rôle : données, applications, supervision, GitOps.
  namespaces = {
    data       = { cpu = "4", memory = "6Gi", pods = "20" }
    apps       = { cpu = "4", memory = "4Gi", pods = "30" }
    monitoring = {}
    argocd     = {}
  }
  quotas = { for k, v in local.namespaces : k => v if length(v) > 0 }
}

resource "kubernetes_namespace_v1" "this" {
  for_each = local.namespaces

  metadata {
    name   = each.key
    labels = { "app.kubernetes.io/part-of" = "nord-live" }
  }
}

resource "kubernetes_resource_quota_v1" "this" {
  for_each = local.quotas

  metadata {
    name      = "plafond"
    namespace = kubernetes_namespace_v1.this[each.key].metadata[0].name
  }

  spec {
    hard = {
      "limits.cpu"    = each.value.cpu
      "limits.memory" = each.value.memory
      pods            = each.value.pods
    }
  }
}
