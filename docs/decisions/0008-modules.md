# 0008: Local modules, for_each keyed by AZ, moved blocks for refactors

- **Status:** Accepted
- **Date:** 2026-12-07

## Context
`terraform/local/network.tf` held the whole network inline, with subnets built by `count`.
Phase 7 needs the same network on real AWS, and later phases may need more than one
(a sandbox, a GPU cluster VPC). `count` also ties each subnet to its list position, so
removing an AZ from the middle renumbers and replaces the ones after it.

## Options considered
1. **Copy network.tf into each stack:** quick; every fix then has to be made N times.
2. **Local module in `terraform/modules/network`:** one definition, called from each stack.
3. **Public registry module (terraform-aws-modules/vpc):** feature-rich and widely used, but
   hides the resources this project is meant to teach, and pulls in options we don't need.

## Decision
Option 2. Subnets and their route table associations use `for_each` keyed by AZ name, and each
AZ's subnet number comes from its position in the region's AZ list, so CIDRs are stable.
The move from root resources to `module.network.*` is done with `moved` blocks (`moves.tf`),
so the refactor changes state addresses only, with no infrastructure replaced.
Modules declare a lower provider bound only (`>= 6.0`); the root pins (`~> 6.75`).

## Consequences
- `terraform init` is needed after adding or changing a module's `source`.
- Inside a module only its outputs are visible to callers; anything else they need must be added as an output.
- `moves.tf` can be deleted once every state using the old addresses has been applied.
- Registry modules (option 3) are worth reading later as an example of a production module interface.
