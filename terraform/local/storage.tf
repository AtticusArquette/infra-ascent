# An S3 bucket for build artifacts, configured the way production buckets should be:
# versioned, encrypted, and impossible to make public by accident.

data "aws_caller_identity" "current" {}

resource "aws_s3_bucket" "artifacts" {
  # Bucket names are global across ALL of AWS, so the account ID keeps ours unique.
  bucket        = "${var.name}-artifacts-${data.aws_caller_identity.current.account_id}"
  force_destroy = true # LOCAL ONLY: lets destroy delete a bucket that still has objects in it

  tags = { Name = "${var.name}-artifacts" }

  # LOCAL ONLY: moto doesn't report bucket tags back, so every plan
  # wanted to re-add them (perpetual diff). Remove this for real AWS.
  lifecycle {
    ignore_changes = [tags, tags_all]
  }
}

resource "aws_s3_bucket_versioning" "artifacts" {
  bucket = aws_s3_bucket.artifacts.id

  versioning_configuration {
    status = "Enabled" # overwrites and deletes keep the old version
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "artifacts" {
  bucket = aws_s3_bucket.artifacts.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "artifacts" {
  bucket = aws_s3_bucket.artifacts.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
