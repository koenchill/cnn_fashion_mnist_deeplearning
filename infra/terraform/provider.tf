# AWS provider is always registered so `terraform init` is stable.
# Resources are created only when var.cloud == "aws" (see main.tf).
# When cloud is empty, skip credential checks so local plan stays outputs-only.

provider "aws" {
  region                      = var.region != "" ? var.region : "us-east-1"
  skip_credentials_validation = var.cloud != "aws"
  skip_requesting_account_id  = var.cloud != "aws"
  skip_metadata_api_check     = var.cloud != "aws"
}

# provider "google" {
#   project = var.project_id
#   region  = var.region
# }
#
# provider "azurerm" {
#   features {}
# }
