# Provider configuration is intentionally unset.
# This stack is cloud-agnostic until data/*.tfvars.json sets var.cloud.
#
# When ready to deploy, set "cloud" to aws | gcp | azure and uncomment
# the matching block. Keep credentials out of git (use OIDC / env vars).

# provider "aws" {
#   region = var.region
# }

# provider "google" {
#   project = var.project_id
#   region  = var.region
# }

# provider "azurerm" {
#   features {}
# }
