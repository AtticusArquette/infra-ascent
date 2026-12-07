# A VPC with one public and one private subnet per AZ, an internet gateway, and a route
# table each for public and private. No NAT Gateway: it bills hourly (see Module 01).
#
# Subnets use for_each keyed by AZ name, not count. Removing an AZ from the middle of the list
# removes only that AZ's resources; with count, every subnet after it would be renumbered
# and replaced.

data "aws_availability_zones" "available" {
  state = "available"
}

locals {
  azs = length(var.azs) > 0 ? var.azs : slice(data.aws_availability_zones.available.names, 0, var.az_count)

  # Each AZ's subnet number comes from its position in the REGION's list, not in local.azs:
  # eu-west-2a is always 0, 2b always 1, 2c always 2. So 2c keeps 10.20.2.0/24 even if 2b
  # is dropped, and no subnet ever has to change its CIDR (which would force replacement).
  netnum = { for az in local.azs : az => index(data.aws_availability_zones.available.names, az) }
}

resource "aws_vpc" "main" {
  cidr_block           = var.vpc_cidr
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = { Name = "${var.name}-vpc" }
}

# cidrsubnet("10.20.0.0/16", 8, n) = 10.20.n.0/24. Public: 10.20.0-9.x; private: 10.20.10+.x.
resource "aws_subnet" "public" {
  for_each = local.netnum # key = AZ name, value = subnet number

  vpc_id                  = aws_vpc.main.id
  availability_zone       = each.key
  cidr_block              = cidrsubnet(var.vpc_cidr, 8, each.value)
  map_public_ip_on_launch = true

  tags = { Name = "${var.name}-public-${each.key}", tier = "public" }
}

resource "aws_subnet" "private" {
  for_each = local.netnum

  vpc_id            = aws_vpc.main.id
  availability_zone = each.key
  cidr_block        = cidrsubnet(var.vpc_cidr, 8, each.value + 10)

  tags = { Name = "${var.name}-private-${each.key}", tier = "private" }
}

resource "aws_internet_gateway" "main" {
  vpc_id = aws_vpc.main.id
  tags   = { Name = "${var.name}-igw" }
}

# Public = has a default route to the internet gateway. That route is the ONLY thing
# that makes a subnet "public" in AWS.
resource "aws_route_table" "public" {
  vpc_id = aws_vpc.main.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.main.id
  }

  tags = { Name = "${var.name}-public-rt" }
}

# for_each over another resource's map: one association per subnet, same keys (AZ names).
resource "aws_route_table_association" "public" {
  for_each = aws_subnet.public

  subnet_id      = each.value.id
  route_table_id = aws_route_table.public.id
}

# Private = only the implicit local route (VPC CIDR -> local). No way out to the internet.
resource "aws_route_table" "private" {
  vpc_id = aws_vpc.main.id
  tags   = { Name = "${var.name}-private-rt" }
}

resource "aws_route_table_association" "private" {
  for_each = aws_subnet.private

  subnet_id      = each.value.id
  route_table_id = aws_route_table.private.id
}

# The app's firewall: port 8000 from inside the VPC only; all outbound allowed.
resource "aws_security_group" "app" {
  name        = "${var.name}-app"
  description = "infra-ascent app: port 8000 from inside the VPC"
  vpc_id      = aws_vpc.main.id

  ingress {
    description = "App port from inside the VPC"
    from_port   = 8000
    to_port     = 8000
    protocol    = "tcp"
    cidr_blocks = [var.vpc_cidr]
  }

  egress {
    description = "All outbound"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = { Name = "${var.name}-app-sg" }
}
