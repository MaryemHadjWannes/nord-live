terraform {
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.36"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

locals {
  labels = { app = "db" }
}

resource "random_password" "db" {
  length  = 24
  special = false
}

# Même secret dans chaque namespace qui en a besoin (data pour la base, apps pour les services).
resource "kubernetes_secret_v1" "credentials" {
  for_each = toset(concat([var.namespace], var.extra_secret_namespaces))

  metadata {
    name      = "db-credentials"
    namespace = each.key
  }

  data = {
    POSTGRES_USER     = "nordlive"
    POSTGRES_DB       = "nordlive"
    POSTGRES_PASSWORD = random_password.db.result
  }
}

# Le schéma est monté dans /docker-entrypoint-initdb.d : l'image l'exécute au premier démarrage.
resource "kubernetes_config_map_v1" "init" {
  metadata {
    name      = "db-init"
    namespace = var.namespace
  }

  data = {
    "init.sql" = file(var.init_sql_path)
  }
}

resource "kubernetes_service_v1" "db" {
  metadata {
    name      = "db"
    namespace = var.namespace
  }

  spec {
    selector = local.labels
    port {
      port        = 5432
      target_port = 5432
    }
  }
}

resource "kubernetes_stateful_set_v1" "db" {
  metadata {
    name      = "db"
    namespace = var.namespace
  }

  spec {
    service_name = kubernetes_service_v1.db.metadata[0].name
    replicas     = 1

    selector {
      match_labels = local.labels
    }

    template {
      metadata {
        labels = local.labels
      }

      spec {
        container {
          name  = "postgis"
          image = "postgis/postgis:16-3.4"

          env_from {
            secret_ref {
              name = kubernetes_secret_v1.credentials[var.namespace].metadata[0].name
            }
          }
          # Le volume contient lost+found : PGDATA doit être un sous-dossier.
          env {
            name  = "PGDATA"
            value = "/var/lib/postgresql/data/pgdata"
          }

          port {
            container_port = 5432
          }

          volume_mount {
            name       = "data"
            mount_path = "/var/lib/postgresql/data"
          }
          volume_mount {
            name       = "init"
            mount_path = "/docker-entrypoint-initdb.d"
            read_only  = true
          }

          readiness_probe {
            exec {
              command = ["pg_isready", "-U", "nordlive", "-d", "nordlive"]
            }
            period_seconds = 10
          }

          resources {
            requests = { cpu = "100m", memory = "256Mi" }
            limits   = { memory = "768Mi" }
          }
        }

        volume {
          name = "init"
          config_map {
            name = kubernetes_config_map_v1.init.metadata[0].name
          }
        }
      }
    }

    volume_claim_template {
      metadata {
        name = "data"
      }
      spec {
        access_modes = ["ReadWriteOnce"]
        resources {
          requests = { storage = var.storage_size }
        }
      }
    }
  }
}
