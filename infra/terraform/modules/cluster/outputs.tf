output "name" {
  description = "Nom du cluster."
  value       = kind_cluster.this.name
}

output "kubeconfig_path" {
  description = "Chemin du kubeconfig, pour kubectl."
  value       = pathexpand(var.kubeconfig_path)
}
