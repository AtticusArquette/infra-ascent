# A module's outputs are its public interface: the only values a caller can read.
# Everything else inside it is private.

output "vpc_id" {
  description = "ID of the VPC."
  value       = aws_vpc.main.id
}

output "public_subnets" {
  description = "Public subnet CIDR per AZ."
  value       = { for az, s in aws_subnet.public : az => s.cidr_block }
}

output "private_subnets" {
  description = "Private subnet CIDR per AZ."
  value       = { for az, s in aws_subnet.private : az => s.cidr_block }
}

output "public_subnet_ids" {
  description = "Public subnet ID per AZ."
  value       = { for az, s in aws_subnet.public : az => s.id }
}

output "private_subnet_ids" {
  description = "Private subnet ID per AZ."
  value       = { for az, s in aws_subnet.private : az => s.id }
}

output "app_security_group_id" {
  description = "ID of the app security group."
  value       = aws_security_group.app.id
}
