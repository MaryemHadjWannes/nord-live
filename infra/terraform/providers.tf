# Les providers lisent le kubeconfig écrit lors de la création du cluster.
# Étape 1 : terraform apply -target=module.cluster   (voir make tf-up)
# Étape 2 : terraform apply

provider "kubernetes" {
  config_path = pathexpand(var.kubeconfig_path)
}

provider "helm" {
  kubernetes {
    config_path = pathexpand(var.kubeconfig_path)
  }
}

provider "kubectl" {
  config_path      = pathexpand(var.kubeconfig_path)
  load_config_file = true
}
