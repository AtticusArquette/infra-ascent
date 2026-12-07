variable "region" {
  description = "AWS region for the state bucket."
  type        = string
  default     = "eu-west-2"
}

variable "aws_endpoint" {
  description = "LOCAL ONLY: where API calls go. moto's server from compose.yaml."
  type        = string
  default     = "http://localhost:5000"
}

variable "name" {
  description = "Prefix for resource names."
  type        = string
  default     = "ascent"
}
