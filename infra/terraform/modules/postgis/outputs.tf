output "host" {
  description = "Adresse de la base depuis le cluster."
  value       = "db.${var.namespace}.svc"
}

output "password" {
  description = "Mot de passe généré (état Terraform uniquement)."
  value       = random_password.db.result
  sensitive   = true
}

output "secret_name" {
  description = "Nom du secret contenant POSTGRES_USER, POSTGRES_DB et POSTGRES_PASSWORD."
  value       = "db-credentials"
}
