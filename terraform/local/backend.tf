# Where this stack's state lives: an S3 bucket (made by terraform/bootstrap), not a local file.
#
# The block is deliberately empty ("partial configuration"). A backend block can't use
# variables, so the settings come from a file at init time instead:
#
#   terraform init -backend-config=local.s3.tfbackend
#
# Phase 7 adds an aws.s3.tfbackend next to it: same code, different state location.
terraform {
  backend "s3" {}
}
