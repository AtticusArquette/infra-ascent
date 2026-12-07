# Module: network

One VPC with a public and a private subnet per AZ, an internet gateway, public and private
route tables, and an app security group (port 8000 from inside the VPC). No NAT Gateway.

```hcl
module "network" {
  source   = "../modules/network"
  name     = "ascent"
  vpc_cidr = "10.20.0.0/16"
  az_count = 2                       # or: azs = ["eu-west-2a", "eu-west-2c"]
}
```

| Input | Type | Default | |
| --- | --- | --- | --- |
| `name` | string | (required) | Prefix for names and Name tags |
| `vpc_cidr` | string | (required) | VPC CIDR, a /16 |
| `az_count` | number | 2 | First N AZs of the region (1 to 3) |
| `azs` | list(string) | [] | Exact AZs; overrides `az_count` |

Outputs: `vpc_id`, `public_subnets`, `private_subnets` (AZ to CIDR), `public_subnet_ids`,
`private_subnet_ids` (AZ to ID), `app_security_group_id`.

Subnet numbers follow each AZ's position in the region (2a = 0, 2b = 1, 2c = 2), so CIDRs
never change when AZs are added or removed. Public: `x.x.N.0/24`; private: `x.x.(N+10).0/24`.
