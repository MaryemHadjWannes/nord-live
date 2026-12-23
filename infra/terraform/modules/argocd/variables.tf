variable "namespace" {
  description = "Namespace d'Argo CD."
  type        = string
}

variable "chart_version" {
  description = "Version du chart Helm argo-cd."
  type        = string
  default     = "7.7.10"
}

variable "repo_url" {
  description = "Dépôt Git surveillé par Argo CD."
  type        = string
  default     = "https://github.com/MaryemHadjWannes/nord-live"
}

variable "revision" {
  description = "Branche ou tag suivi."
  type        = string
  default     = "main"
}

variable "app_namespace" {
  description = "Namespace où l'application est déployée."
  type        = string
}
