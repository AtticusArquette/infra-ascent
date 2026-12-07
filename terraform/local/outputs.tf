output "vpc_id" {
  description = "ID of the VPC."
  value       = module.network.vpc_id
}

output "public_subnets" {
  description = "Public subnet CIDR per AZ."
  value       = module.network.public_subnets
}

output "private_subnets" {
  description = "Private subnet CIDR per AZ."
  value       = module.network.private_subnets
}

output "artifacts_bucket" {
  description = "Name of the artifacts bucket."
  value       = aws_s3_bucket.artifacts.bucket
}

output "app_role_arn" {
  description = "ARN of the app's IAM role."
  value       = aws_iam_role.app.arn
}
