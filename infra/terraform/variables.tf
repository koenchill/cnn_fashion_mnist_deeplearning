variable "project_name" {
  description = "Name used for cloud resources."
  type        = string
  default     = "fashion-mnist-api"
}

variable "environment" {
  description = "Deployment environment (staging or production)."
  type        = string
  default     = "staging"
}
