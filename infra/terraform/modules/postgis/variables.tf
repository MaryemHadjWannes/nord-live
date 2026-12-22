variable "namespace" {
  description = "Namespace de la base."
  type        = string
}

variable "init_sql_path" {
  description = "Chemin du schéma SQL exécuté au premier démarrage."
  type        = string
}

variable "storage_size" {
  description = "Taille du volume de données."
  type        = string
  default     = "2Gi"
}
