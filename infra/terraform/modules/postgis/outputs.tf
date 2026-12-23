output "host" {
  description = "Adresse de la base depuis le cluster."
  value       = "db.${var.namespace}.svc"
}

output "password" {
  description = "Mot de passe généré (état Terraform uniquement)."
  value       = random_password.db.result
  sensitive   = true
}
