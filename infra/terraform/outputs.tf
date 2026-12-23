output "kubeconfig" {
  description = "Utilisation : export KUBECONFIG=$(terraform output -raw kubeconfig)"
  value       = module.cluster.kubeconfig_path
}

output "kafka_bootstrap" {
  description = "Adresse Kafka pour les applications."
  value       = module.kafka.bootstrap
}

output "argocd_password_command" {
  description = "Commande pour lire le mot de passe admin d'Argo CD."
  value       = "kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d"
}
