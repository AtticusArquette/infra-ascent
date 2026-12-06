output "vpc_id" {
  description = "ID of the VPC."
  value       = aws_vpc.main.id
}

output "public_subnets" {
  description = "Public subnet CIDR per AZ."
  value       = { for s in aws_subnet.public : s.availability_zone => s.cidr_block }
}

output "private_subnets" {
  description = "Private subnet CIDR per AZ."
  value       = { for s in aws_subnet.private : s.availability_zone => s.cidr_block }
}

output "artifacts_bucket" {
  description = "Name of the artifacts bucket."
  value       = aws_s3_bucket.artifacts.bucket
}

output "app_role_arn" {
  description = "ARN of the app's IAM role."
  value       = aws_iam_role.app.arn
}
