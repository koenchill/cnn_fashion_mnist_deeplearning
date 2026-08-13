variable "name" {
  type = string
}

variable "cidr_block" {
  type    = string
  default = "10.50.0.0/16"
}

variable "az_count" {
  type    = number
  default = 2
}

variable "single_nat_gateway" {
  type        = bool
  description = "One NAT for non-prod; prod should set false"
  default     = true
}

variable "tags" {
  type    = map(string)
  default = {}
}
