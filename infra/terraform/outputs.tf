output "kubeconfig" {
  description = "Utilisation : export KUBECONFIG=$(terraform output -raw kubeconfig)"
  value       = module.cluster.kubeconfig_path
}
