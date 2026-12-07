# Which Terraform and which provider versions this configuration works with.
# `terraform init` writes the exact provider version it picked into .terraform.lock.hcl:
# commit that file, so every machine (and CI) uses the same provider build.
terraform {
  required_version = ">= 1.14"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.75" # any 6.x from 6.75 up, never 7.0 (a major version may break things)
    }
  }
}
