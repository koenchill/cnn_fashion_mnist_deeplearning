output "environment" {
  description = "Active environment from data/*.tfvars.json."
  value       = var.environment
}

output "cloud" {
  description = "Selected cloud platform, or empty if unset."
  value       = var.cloud
}

output "cluster_name" {
  description = "Intended Kubernetes cluster name."
  value       = var.cluster_name
}

output "kubernetes_namespace" {
  description = "Intended workload namespace."
  value       = var.kubernetes_namespace
}

output "domain" {
  description = "Public hostname for the API."
  value       = var.domain
}

output "name_prefix" {
  description = "Resource name prefix derived from project and environment."
  value       = local.name_prefix
}
