variable "name" {
  description = "Nom du cluster kind."
  type        = string
}

variable "kubeconfig_path" {
  description = "Chemin du kubeconfig écrit par kind."
  type        = string
}

variable "node_image" {
  description = "Image des nœuds kind (fixe la version de Kubernetes)."
  type        = string
  default     = "kindest/node:v1.31.4"
}

variable "http_host_port" {
  description = "Port de la machine redirigé vers l'Ingress (port 80 du cluster)."
  type        = number
  default     = 8080
}
