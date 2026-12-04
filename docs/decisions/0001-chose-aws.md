# 0001: Chose AWS over Azure for phases 2-3

- **Status:** Accepted
- **Date:** 2026-12-04

## Context
Phases 2 (Terraform) and 3 (managed Kubernetes) need one public cloud. The goal is
employable DevOps skills, kept within a hobby budget. My background is MCSA (Windows/AD)
and CCNA networking.

## Options considered
1. **AWS (EKS):** largest market share and the most DevOps job listings; the biggest
   Terraform provider and community; $100 to $200 of new-customer Free Tier credits.
   Cons: EKS control plane is billed hourly even when idle; IAM has a steep curve.
2. **Azure (AKS):** builds directly on MCSA skills (Entra ID, hybrid AD); the AKS free tier
   control plane costs nothing. Cons: fewer DevOps/platform listings than AWS in my target market.

## Decision
AWS, region **eu-west-2 (London)**, Terraform for all infrastructure, EKS for managed Kubernetes.

## Consequences
- Most Kubernetes learning happens on k3s on the ThinkCentre (free); EKS only for focused
  sessions ending in `terraform destroy`.
- GPU work (phase 6) uses a neocloud, because GPUs are not realistic on the Free plan.
- Azure stays a possible later comparison exercise ("port phase 2 to AKS").
