terraform {
  required_providers {
    helm = {
      source  = "hashicorp/helm"
      version = "~> 2.17"
    }
  }
}

# Réglages recommandés pour kind : le contrôleur se place sur le nœud labellisé ingress-ready
# et écoute directement sur son port 80 (relié au port 8080 de la machine par le module cluster).
resource "helm_release" "ingress_nginx" {
  name             = "ingress-nginx"
  namespace        = "ingress-nginx"
  create_namespace = true
  repository       = "https://kubernetes.github.io/ingress-nginx"
  chart            = "ingress-nginx"
  version          = var.chart_version

  wait    = true
  timeout = 600

  values = [yamlencode({
    controller = {
      hostPort                 = { enabled = true }
      service                  = { type = "NodePort" }
      publishService           = { enabled = false }
      watchIngressWithoutClass = true
      nodeSelector             = { "ingress-ready" = "true" }
      tolerations = [{
        key      = "node-role.kubernetes.io/control-plane"
        operator = "Equal"
        effect   = "NoSchedule"
      }]
    }
  })]
}
