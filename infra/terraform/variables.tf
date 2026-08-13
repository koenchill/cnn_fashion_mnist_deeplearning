variable "project_name" {
  description = "Stable name for the Fashion-MNIST stack across clouds."
  type        = string
}

variable "environment" {
  description = "Deployment environment. Must match a file in data/."
  type        = string

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be dev or prod."
  }
}

variable "cloud" {
  description = "Target platform. Empty until a cloud is chosen; AWS modules activate when set to aws."
  type        = string
  default     = ""

  validation {
    condition     = contains(["", "aws", "gcp", "azure"], var.cloud)
    error_message = "cloud must be empty or one of: aws, gcp, azure."
  }
}

variable "region" {
  description = "Cloud region or location. Required when cloud is set."
  type        = string
  default     = ""

  validation {
    condition     = var.cloud == "" || var.region != ""
    error_message = "region is required when cloud is set."
  }
}

variable "project_id" {
  description = "Optional cloud project/subscription/account id."
  type        = string
  default     = ""
}

variable "cluster_name" {
  description = "Kubernetes cluster name (cloud-agnostic)."
  type        = string
}

variable "kubernetes_namespace" {
  description = "Namespace for the API workload."
  type        = string
}

variable "domain" {
  description = "Public hostname for ingress."
  type        = string
}

variable "image_repository" {
  description = "API container image repository."
  type        = string
}

variable "image_tag" {
  description = "API container image tag."
  type        = string
}

variable "frontend_image_repository" {
  description = "Frontend container image repository."
  type        = string
}

variable "frontend_image_tag" {
  description = "Frontend container image tag."
  type        = string
}

variable "replica_count" {
  description = "Desired API pod replicas when autoscaling is off."
  type        = number
}

variable "workers" {
  description = "API worker processes per replica."
  type        = number
}

variable "min_replicas" {
  description = "Autoscaling floor."
  type        = number
}

variable "max_replicas" {
  description = "Autoscaling ceiling."
  type        = number
}

variable "cpu_request" {
  description = "API CPU request (Kubernetes quantity)."
  type        = string
}

variable "cpu_limit" {
  description = "API CPU limit (Kubernetes quantity)."
  type        = string
}

variable "memory_request" {
  description = "API memory request (Kubernetes quantity)."
  type        = string
}

variable "memory_limit" {
  description = "API memory limit (Kubernetes quantity)."
  type        = string
}

variable "target_cpu_utilization" {
  description = "HPA CPU target percent."
  type        = number
}

variable "target_memory_utilization" {
  description = "HPA memory target percent."
  type        = number
}

variable "vpc_cidr" {
  description = "VPC CIDR when cloud is aws."
  type        = string
  default     = "10.50.0.0/16"
}

variable "single_nat_gateway" {
  description = "Use one NAT gateway (dev). Prod should be false."
  type        = bool
  default     = true
}

variable "cluster_version" {
  description = "EKS version."
  type        = string
  default     = "1.31"
}

variable "endpoint_public_access" {
  description = "EKS public API endpoint. Keep false in prod when possible."
  type        = bool
  default     = false
}

variable "node_instance_types" {
  description = "EKS node instance types. TFLite workers still need RAM (t3.xlarge default)."
  type        = list(string)
  default     = ["t3.xlarge"]
}

variable "node_desired_size" {
  type    = number
  default = 2
}

variable "node_min_size" {
  type    = number
  default = 2
}

variable "node_max_size" {
  type    = number
  default = 4
}

variable "github_org" {
  type    = string
  default = "koenchill"
}

variable "github_repo" {
  type    = string
  default = "cnn_fashion_mnist_deeplearning"
}

variable "state_bucket_name" {
  description = "Bootstrap S3 bucket name (placeholder until unique name is chosen)."
  type        = string
}

variable "lock_table_name" {
  type = string
}

variable "access_log_bucket_name" {
  type = string
}

variable "ecr_tag_mutability" {
  description = "MUTABLE for floating tags like dev-latest; IMMUTABLE for prod release tags."
  type        = string
  default     = "MUTABLE"
}

variable "manage_github_oidc" {
  description = "Create the account GitHub OIDC provider (true on the first environment only)."
  type        = bool
  default     = true
}

variable "irsa_service_account" {
  type    = string
  default = "fashion-mnist-api"
}

variable "frontend_replica_count" {
  description = "Frontend UI replicas."
  type        = number
}

variable "frontend_cpu_request" {
  type = string
}

variable "frontend_cpu_limit" {
  type = string
}

variable "frontend_memory_request" {
  type = string
}

variable "frontend_memory_limit" {
  type = string
}

variable "model_bucket_name" {
  description = "S3 bucket for the gitignored TFLite artifact (backend). Placeholder until unique."
  type        = string
}

