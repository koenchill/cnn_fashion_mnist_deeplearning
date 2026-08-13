variable "project_name" {
  description = "Stable name for the Fashion-MNIST API across clouds."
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
  description = "Target platform. Empty until a cloud is chosen."
  type        = string
  default     = ""

  validation {
    condition     = contains(["", "aws", "gcp", "azure"], var.cloud)
    error_message = "cloud must be empty or one of: aws, gcp, azure."
  }
}

variable "region" {
  description = "Cloud region or location. Empty until a cloud is chosen."
  type        = string
  default     = ""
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
  description = "Container image repository."
  type        = string
}

variable "image_tag" {
  description = "Container image tag."
  type        = string
}

variable "replica_count" {
  description = "Desired pod replicas when autoscaling is off."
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
  description = "CPU request (Kubernetes quantity)."
  type        = string
}

variable "cpu_limit" {
  description = "CPU limit (Kubernetes quantity)."
  type        = string
}

variable "memory_request" {
  description = "Memory request (Kubernetes quantity)."
  type        = string
}

variable "memory_limit" {
  description = "Memory limit (Kubernetes quantity)."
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
