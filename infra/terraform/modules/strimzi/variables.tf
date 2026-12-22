variable "namespace" {
  description = "Namespace où installer l'opérateur (et où vivra Kafka)."
  type        = string
}

variable "chart_version" {
  description = "Version du chart Helm Strimzi."
  type        = string
  default     = "1.0.0"
}
