# The network now comes from a reusable module (terraform/modules/network).
# This file only says WHICH network: its name, CIDR and AZs. The module says HOW to build one.

module "network" {
  source = "../modules/network"

  name     = var.name
  vpc_cidr = var.vpc_cidr
  az_count = var.az_count
  azs      = var.azs
}
