locals {
  name_prefix = "${var.project_name}-${var.environment}"

  tags = {
    Project     = var.project_name
    Environment = var.environment
    Cloud       = var.cloud == "" ? "unset" : var.cloud
    ManagedBy   = "terraform"
  }

  # Workload contract shared by every cloud. Resource modules (aws/gcp/azure)
  # should consume this map instead of reading tfvars directly.
  workload = {
    cluster_name          = var.cluster_name
    namespace             = var.kubernetes_namespace
    domain                = var.domain
    image_repository      = var.image_repository
    image_tag             = var.image_tag
    replica_count         = var.replica_count
    workers               = var.workers
    min_replicas          = var.min_replicas
    max_replicas          = var.max_replicas
    cpu_request           = var.cpu_request
    cpu_limit             = var.cpu_limit
    memory_request        = var.memory_request
    memory_limit          = var.memory_limit
    target_cpu_percent    = var.target_cpu_utilization
    target_memory_percent = var.target_memory_utilization
  }
}

# No cloud resources yet. When var.cloud is set, call a platform module:
#
# module "platform" {
#   source = "./modules/${var.cloud}"
#   name   = local.name_prefix
#   tags   = local.tags
#   app    = local.workload
# }
