variable "namespace" {
  description = "Namespace d'Argo CD."
  type        = string
}

variable "chart_version" {
  description = "Version du chart Helm argo-cd."
  type        = string
  default     = "7.7.10"
}
