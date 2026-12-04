# 0004: Build locally for free; move to real AWS only in the final phase

- **Status:** Accepted (supersedes the AWS-account parts of 0002)
- **Date:** 2026-12-04

## Context
At sign-up AWS matched my details to a previously registered account, so a new account is not
eligible for the Free plan or the $100-$200 Free Tier credits: every cent would be pay-as-you-go.
I want the learning to cost nothing until the skills and habits are solid.

LocalStack, the usual local AWS emulator, has required an account and auth token since March 2026.

## Options considered
1. **Paid AWS account with enforced guardrails** (budget action + deny policy): real AWS from day one,
   but real money and real risk while still learning.
2. **LocalStack Hobby:** free, but needs another vendor account and token.
3. **Local-first:** moto server (open source, MIT, no account) emulates the AWS APIs in Docker;
   k3s on the ThinkCentre replaces EKS; Terraform targets moto or local providers.

## Decision
Option 3. Real AWS is the final transition: once phases 1-6 work locally, the last phase moves the
same Terraform and pipelines onto a real account with the guardrails from option 1
(`policies/deny-spend.json` is kept ready for that).

## Consequences
- Zero cost and zero risk: `docker compose down` wipes the emulator.
- The AWS CLI, boto3 and Terraform are used exactly as for real AWS, pointed at
  `http://localhost:5000` through the `local` profile.
- Emulators are not perfect: IAM policies are not enforced by default, and some services are shallow.
  Real IAM behaviour and billing are learned in the transition phase.
- The real account (if one exists) keeps root MFA and is left empty until then.
