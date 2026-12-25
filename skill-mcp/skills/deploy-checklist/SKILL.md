---
name: deploy-checklist
description: "Pre-deployment checklist: type-check, tests, build, environment variables, migrations, rollback plan. Blocks deployment on any failure."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
allowed-tools: Bash, Read, Glob
---

# Deploy Checklist

A blocking pre-deployment verification workflow. Every check must pass before deployment proceeds.

## STEP 1: CODE QUALITY GATE

Run in sequence — halt on any failure:

1. Type-check: `npx tsc --noEmit` (or project equivalent)
2. Lint: run the project's linter if configured
3. Tests: run the full test suite
4. Build: run the production build

Report exact error output for any failure. Do not skip or mark as "optional".

## STEP 2: ENVIRONMENT VARIABLES

Check that all required environment variables are documented and present:
- Read `.env.example` or any env documentation
- Verify no hardcoded secrets or development-only values in production code
- Confirm environment-specific config (API URLs, feature flags) is correct for the target environment

## STEP 3: DATABASE MIGRATIONS

If the project uses a database:
- List any pending migrations
- Confirm migrations are backward-compatible with the current production schema
- Identify any irreversible operations (column drops, type changes) and flag them for explicit approval

## STEP 4: DEPENDENCY AUDIT

Check `npm audit` or `yarn audit` for high-severity vulnerabilities. Flag any `critical` or `high` findings.

## STEP 5: ROLLBACK PLAN

Define the rollback procedure for this deployment:
- What steps reverse the deployment if it fails?
- Are database migrations reversible?
- Is the previous artifact or image still available?

Document the rollback steps explicitly.

## STEP 6: DEPLOYMENT APPROVAL

Present a summary:
- All checks: PASS / FAIL
- Risks identified
- Rollback plan

If all checks pass, output: "Deployment checklist complete — ready to deploy."
If any check fails, output: "Deployment blocked — [list of failures]."

## ANTI-PATTERNS

- Marking checks as passed without running them
- Skipping the build step "because it worked locally"
- Deploying with known failing tests
- Not having a rollback plan
