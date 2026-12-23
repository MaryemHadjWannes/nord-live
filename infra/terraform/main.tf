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
