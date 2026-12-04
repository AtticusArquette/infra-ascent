# 0002: Single AWS account, "advanced" sign-up, Free plan, no access keys

- **Status:** Superseded by 0004 (kept as the plan for the phase 7 AWS account)
- **Date:** 2026-12-04

## Context
AWS offers two sign-up paths:
- **Sign up for AWS (new):** projects owned by an AWS Builder ID, no root user, one fixed
  Region, AWS-managed Organizations policies, IAM users for programmatic access only.
- **Sign up for AWS (advanced):** the classic account with a root user, any Region, and
  IAM users with console access.

Separately, a new account is on the **Free plan** (no charges, up to 6 months or until
credits run out) or the **Paid plan**. Creating or joining AWS Organizations, or setting up
Control Tower, upgrades the account to Paid and immediately expires Free Tier credits.
IAM Identity Center, when used to sign in to AWS accounts, needs an organization instance
(and so an Organization), so it falls under the same rule.

## Options considered
1. **New experience:** fastest start, but hides IAM, which is the thing I need to learn,
   and fixes the Region.
2. **Advanced, multi-account with Organizations + Identity Center:** best practice for
   companies, but it burns the Free Tier credits on day one.
3. **Advanced, single account, IAM admin user, `aws login`:** real IAM, real root-user
   hygiene, keeps credits.

## Decision
Option 3:
- Root user: strong password plus MFA, no access keys, used only for root-only tasks.
- Day-to-day: IAM user `ascent-admin` in group `admins` (AdministratorAccess) with MFA.
- CLI/SDK: `aws login` (AWS CLI 2.32.0+) for short-lived, auto-rotated credentials.
  No `aws configure` access keys on any machine.
- Guardrails: AWS Budgets alerts at $10 / $25 / $50, and Free Tier usage alerts.

## Consequences
- I practise the IAM model that interviews and real jobs assume.
- No Organizations, so no SCPs yet. Revisit (new ADR) once the Free plan ends or I upgrade.
- boto3 needs `botocore[crt]` to use `aws login` credentials.
- CI (GitHub Actions) will use OIDC role assumption later, not stored keys (future ADR).
