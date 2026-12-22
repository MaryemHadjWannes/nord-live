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

variable "http_host_port" {
  description = "Port local qui mène à l'Ingress (http://nord-live.localtest.me:8080)."
  type        = number
  default     = 8080
}
