# The bucket that holds every OTHER stack's Terraform state.
#
# Chicken and egg: this stack can't keep its own state in a bucket it hasn't created yet,
# so its state stays in a local terraform.tfstate (git-ignored). It is tiny and rarely changes.

data "aws_caller_identity" "current" {}

resource "aws_s3_bucket" "tfstate" {
  # Bucket names are global across all AWS accounts: the account ID keeps ours unique.
  bucket = "${var.name}-tfstate-${data.aws_caller_identity.current.account_id}"

  tags = { Name = "${var.name}-tfstate" }

  lifecycle {
    # Losing this bucket means Terraform forgets everything it manages.
    # `terraform destroy` here fails on purpose; remove this line first if you really mean it.
    prevent_destroy = true

    # LOCAL ONLY: moto doesn't report bucket tags back (perpetual diff, see Day 5).
    ignore_changes = [tags, tags_all]
  }
}

# Every state write becomes a new object version: the undo history for your infrastructure.
resource "aws_s3_bucket_versioning" "tfstate" {
  bucket = aws_s3_bucket.tfstate.id

  versioning_configuration {
    status = "Enabled"
  }
}

# State files contain resource IDs, IPs and sometimes secrets: encrypt them at rest.
resource "aws_s3_bucket_server_side_encryption_configuration" "tfstate" {
  bucket = aws_s3_bucket.tfstate.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "tfstate" {
  bucket = aws_s3_bucket.tfstate.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
