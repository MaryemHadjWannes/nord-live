output "kubeconfig" {
  description = "Utilisation : export KUBECONFIG=$(terraform output -raw kubeconfig)"
  value       = module.cluster.kubeconfig_path
}

output "kafka_bootstrap" {
  description = "Adresse Kafka pour les applications."
  value       = module.kafka.bootstrap
}
