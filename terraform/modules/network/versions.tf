# A module states the LOWEST provider version it works with and leaves the upper bound
# to the root configuration that calls it. The root's .terraform.lock.hcl picks the exact build.
terraform {
  required_version = ">= 1.14"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 6.0"
    }
  }
}
