variable "region" {
  description = "AWS Region to build in."
  type        = string
  default     = "eu-west-2"
}

variable "aws_endpoint" {
  description = "Where API calls go. LOCAL ONLY: the moto container from compose.yaml."
  type        = string
  default     = "http://localhost:5000"
}

variable "name" {
  description = "Prefix for resource names."
  type        = string
  default     = "ascent"
}

variable "vpc_cidr" {
  description = "Address space for the VPC. Subnets are carved out of it with cidrsubnet()."
  type        = string
  default     = "10.20.0.0/16"

  validation {
    condition     = can(cidrnetmask(var.vpc_cidr))
    error_message = "vpc_cidr must be a valid IPv4 CIDR block, e.g. 10.20.0.0/16."
  }
}

variable "az_count" {
  description = "How many Availability Zones to spread subnets across."
  type        = number
  default     = 2

  validation {
    condition     = var.az_count >= 1 && var.az_count <= 3
    error_message = "az_count must be between 1 and 3."
  }
}

variable "azs" {
  description = "Exact AZs to use, such as [\"eu-west-2a\", \"eu-west-2c\"]. Empty = the first az_count AZs."
  type        = list(string)
  default     = []
}
