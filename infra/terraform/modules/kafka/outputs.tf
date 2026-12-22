output "bootstrap" {
  description = "Adresse Kafka depuis le cluster."
  value       = "${var.cluster_name}-kafka-bootstrap.${var.namespace}.svc:9092"
}
