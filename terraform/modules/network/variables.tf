variable "name" {
  description = "Prefix for every resource name and Name tag."
  type        = string
}

variable "vpc_cidr" {
  description = "CIDR block of the VPC, a /16 such as 10.20.0.0/16."
  type        = string

  validation {
    condition     = can(cidrnetmask(var.vpc_cidr))
    error_message = "vpc_cidr must be a valid IPv4 CIDR block, such as 10.20.0.0/16."
  }
}

variable "az_count" {
  description = "How many AZs to use, taken in order from the region's list. Ignored when azs is set."
  type        = number
  default     = 2

  validation {
    condition     = var.az_count >= 1 && var.az_count <= 3
    error_message = "az_count must be 1, 2 or 3."
  }
}

variable "azs" {
  description = "Exact AZs to use, such as [\"eu-west-2a\", \"eu-west-2c\"]. Empty = the first az_count AZs."
  type        = list(string)
  default     = []
}
