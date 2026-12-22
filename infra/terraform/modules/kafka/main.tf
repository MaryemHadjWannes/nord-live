terraform {
  required_providers {
    kubectl = {
      source  = "gavinbunney/kubectl"
      version = "~> 1.14"
    }
  }
}

# kubectl_manifest (et non kubernetes_manifest) : les CRD de Strimzi n'existent pas
# encore au moment du plan, ce provider ne les lit qu'à l'application.

resource "kubectl_manifest" "node_pool" {
  yaml_body = yamlencode({
    apiVersion = "kafka.strimzi.io/v1"
    kind       = "KafkaNodePool"
    metadata = {
      name      = "dual"
      namespace = var.namespace
      labels    = { "strimzi.io/cluster" = var.cluster_name }
    }
    spec = {
      replicas = 1
      roles    = ["controller", "broker"]
      storage = {
        type    = "jbod"
        volumes = [{ id = 0, type = "ephemeral" }]
      }
      resources = {
        requests = { memory = "768Mi", cpu = "200m" }
        limits   = { memory = "1536Mi" }
      }
    }
  })
}

resource "kubectl_manifest" "cluster" {
  yaml_body = yamlencode({
    apiVersion = "kafka.strimzi.io/v1"
    kind       = "Kafka"
    metadata = {
      name      = var.cluster_name
      namespace = var.namespace
    }
    spec = {
      kafka = {
        listeners = [{
          name = "plain"
          port = 9092
          type = "internal"
          tls  = false
        }]
        # Un seul nœud : tous les facteurs de réplication à 1.
        config = {
          "offsets.topic.replication.factor"         = 1
          "transaction.state.log.replication.factor" = 1
          "transaction.state.log.min.isr"            = 1
          "default.replication.factor"               = 1
          "min.insync.replicas"                      = 1
        }
      }
      entityOperator = {
        topicOperator = {}
      }
    }
  })

  depends_on = [kubectl_manifest.node_pool]
}

resource "kubectl_manifest" "topic" {
  for_each = var.topics

  yaml_body = yamlencode({
    apiVersion = "kafka.strimzi.io/v1"
    kind       = "KafkaTopic"
    metadata = {
      name      = each.key
      namespace = var.namespace
      labels    = { "strimzi.io/cluster" = var.cluster_name }
    }
    spec = {
      partitions = each.value.partitions
      replicas   = 1
      config     = { "retention.ms" = tostring(each.value.retention_ms) }
    }
  })

  depends_on = [kubectl_manifest.cluster]
}
