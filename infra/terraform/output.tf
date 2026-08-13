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

output "workload" {
  description = "Backend API, frontend UI, and nginx join contract."
  value       = local.workload
}

output "provision_plan" {
  description = "Every platform and app resource this stack intends to provision when cloud=aws."
  value = {
    platform = [
      "vpc",
      "nat",
      "kms",
      "eks",
      "ecr_backend",
      "ecr_frontend",
      "s3_tflite_models",
      "secretsmanager_api_token",
      "cloudwatch_backend",
      "cloudwatch_frontend",
      "github_oidc_ci_roles",
    ]
    backend  = local.workload.backend
    frontend = local.workload.frontend
    join     = local.workload.join
  }
}

output "vpc_id" {
  description = "AWS VPC id when cloud is aws."
  value       = try(module.network[0].vpc_id, null)
}

output "ecr_api_url" {
  value = try(module.ecr_api[0].repository_url, null)
}

output "ecr_frontend_url" {
  value = try(module.ecr_frontend[0].repository_url, null)
}

output "eks_cluster_name" {
  value = try(module.eks[0].cluster_name, null)
}

output "api_irsa_role_arn" {
  value = try(module.eks[0].api_irsa_role_arn, null)
}

output "api_token_secret_arn" {
  description = "Secrets Manager ARN for API_TOKEN. Put the secret value outside Terraform."
  value       = try(aws_secretsmanager_secret.api_token[0].arn, null)
}

output "ci_build_role_arn" {
  value = try(module.iam_github_oidc[0].ci_build_role_arn, null)
}

output "model_bucket_id" {
  description = "S3 bucket for the backend TFLite artifact."
  value       = try(aws_s3_bucket.models[0].id, null)
}

output "backend_log_group" {
  value = try(aws_cloudwatch_log_group.backend[0].name, null)
}

output "frontend_log_group" {
  value = try(aws_cloudwatch_log_group.frontend[0].name, null)
}
