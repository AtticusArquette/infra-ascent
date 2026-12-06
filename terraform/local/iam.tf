# An IAM role the app will run as (on EC2 now, on EKS later): it may read the artifacts
# bucket and nothing else. Least privilege, written as code.

# Trust policy: WHO may assume the role (here: the EC2 service, on behalf of an instance).
data "aws_iam_policy_document" "app_trust" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "app" {
  name               = "${var.name}-app"
  assume_role_policy = data.aws_iam_policy_document.app_trust.json
}

# Permissions policy: WHAT the role may do once assumed.
data "aws_iam_policy_document" "app_read_artifacts" {
  statement {
    sid       = "ListTheBucket"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.artifacts.arn] # acts on the bucket
  }

  statement {
    sid       = "ReadObjects"
    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.artifacts.arn}/*"] # acts on objects in it
  }
}

resource "aws_iam_role_policy" "app_read_artifacts" {
  name   = "read-artifacts"
  role   = aws_iam_role.app.id
  policy = data.aws_iam_policy_document.app_read_artifacts.json
}
