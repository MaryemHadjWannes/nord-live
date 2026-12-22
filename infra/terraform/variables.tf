variable "cluster_name" {
  description = "Nom du cluster kind local."
  type        = string
  default     = "nord-live"
}

variable "kubeconfig_path" {
  description = "Fichier kubeconfig écrit par kind et lu par les providers Kubernetes et Helm."
  type        = string
  default     = "~/.kube/nord-live.config"
}
