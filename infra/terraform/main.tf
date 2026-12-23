module "cluster" {
  source = "./modules/cluster"

  name            = var.cluster_name
  kubeconfig_path = var.kubeconfig_path
  http_host_port  = var.http_host_port
}

module "namespaces" {
  source = "./modules/namespaces"

  depends_on = [module.cluster]
}

module "strimzi" {
  source = "./modules/strimzi"

  namespace = module.namespaces.names["data"]
}

module "kafka" {
  source = "./modules/kafka"

  namespace = module.namespaces.names["data"]

  depends_on = [module.strimzi]
}

module "postgis" {
  source = "./modules/postgis"

  namespace     = module.namespaces.names["data"]
  init_sql_path = "${path.root}/../../db/init.sql"

  extra_secret_namespaces = [module.namespaces.names["apps"]]
}

module "ingress" {
  source = "./modules/ingress"

  depends_on = [module.cluster]
}

module "monitoring" {
  source = "./modules/monitoring"

  namespace = module.namespaces.names["monitoring"]
}

module "argocd" {
  source = "./modules/argocd"

  namespace     = module.namespaces.names["argocd"]
  app_namespace = module.namespaces.names["apps"]

  # Les CRD ServiceMonitor et PrometheusRule doivent exister avant que l'application les demande.
  depends_on = [module.monitoring, module.kafka, module.postgis]
}
