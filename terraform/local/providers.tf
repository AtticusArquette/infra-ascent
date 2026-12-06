# The AWS provider, pointed at moto on localhost instead of real AWS (ADR 0004).
# Phase 7 copies this folder to terraform/aws/ and deletes everything marked LOCAL ONLY.
provider "aws" {
  region = var.region

  # LOCAL ONLY: moto accepts any credentials, and has no metadata service or real STS checks.
  access_key                  = "test"
  secret_key                  = "test"
  skip_credentials_validation = true
  skip_metadata_api_check     = true
  skip_requesting_account_id  = true
  s3_use_path_style           = true # http://localhost:5000/bucket, not http://bucket.localhost:5000

  # LOCAL ONLY: send every API call for these services to the moto container.
  endpoints {
    ec2 = var.aws_endpoint
    iam = var.aws_endpoint
    s3  = var.aws_endpoint
    sts = var.aws_endpoint
  }

  # Every resource that supports tags gets these, so you can always tell what made it.
  default_tags {
    tags = {
      project    = "infra-ascent"
      managed_by = "terraform"
      env        = "local"
    }
  }
}
