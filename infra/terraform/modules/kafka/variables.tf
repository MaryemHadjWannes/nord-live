variable "namespace" {
  description = "Namespace du cluster Kafka."
  type        = string
}

variable "cluster_name" {
  description = "Nom de la ressource Kafka (les services s'appellent <nom>-kafka-bootstrap)."
  type        = string
  default     = "nord"
}

variable "topics" {
  description = "Topics à créer : partitions et durée de rétention."
  type = map(object({
    partitions   = number
    retention_ms = number
  }))
  default = {
    "vlille.stations" = { partitions = 1, retention_ms = 604800000 }
    "weather.current" = { partitions = 1, retention_ms = 604800000 }
    "air.current"     = { partitions = 1, retention_ms = 604800000 }
    "hubeau.levels"   = { partitions = 1, retention_ms = 604800000 }
    "dead.letter"     = { partitions = 1, retention_ms = 2592000000 }
  }
}
