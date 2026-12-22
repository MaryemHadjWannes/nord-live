output "names" {
  description = "Noms des namespaces créés."
  value       = { for k, v in kubernetes_namespace_v1.this : k => v.metadata[0].name }
}
