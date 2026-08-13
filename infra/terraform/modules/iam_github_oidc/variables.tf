variable "name_prefix" {
  type = string
}

variable "github_org" {
  type = string
}

variable "github_repo" {
  type = string
}

variable "ecr_repository_arns" {
  type        = list(string)
  description = "API and frontend ECR repository ARNs"
}

variable "state_bucket_arn" {
  type = string
}

variable "state_key_prefix" {
  type        = string
  description = "Allowed state object prefix, e.g. envs/dev/"
}

variable "lock_table_arn" {
  type = string
}

variable "manage_github_oidc" {
  type        = bool
  description = "Create the account GitHub OIDC provider (true on first env only)"
  default     = true
}

variable "tags" {
  type    = map(string)
  default = {}
}
