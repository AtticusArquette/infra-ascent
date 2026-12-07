# Same provider setup as terraform/local, minus the services this stack doesn't use.
# Phase 7 copies this folder to terraform/aws-bootstrap/ and deletes everything marked LOCAL ONLY.
provider "aws" {
  region = var.region

  # LOCAL ONLY: moto accepts any credentials, and has no metadata service or real STS checks.
  access_key                  = "test"
  secret_key                  = "test"
  skip_credentials_validation = true
  skip_metadata_api_check     = true
  skip_requesting_account_id  = true
  s3_use_path_style           = true

  # LOCAL ONLY: send S3 and STS calls to the moto container.
  endpoints {
    s3  = var.aws_endpoint
    sts = var.aws_endpoint
  }

  default_tags {
    tags = {
      project    = "infra-ascent"
      managed_by = "terraform"
      env        = "local"
    }
  }
}
