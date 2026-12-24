---
name: migration-plan
description: "Plan a database schema or code migration: analyze impact, generate migration script, define rollback procedure, estimate downtime."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
allowed-tools: Read, Bash, Grep, Glob
---

# Migration Plan

A structured plan for safe database schema changes or large-scale code migrations with explicit rollback procedures.

## STEP 1: UNDERSTAND THE MIGRATION GOAL

Parse $ARGUMENTS for what needs to migrate:
- Database schema change (add/remove/rename column, change type, add index)
- Code migration (rename module, change API, refactor shared type)
- Data migration (backfill values, transform existing records)

## STEP 2: IMPACT ANALYSIS

Identify everything affected by the change:
- For schema changes: which queries, ORM models, and API responses reference the changed column/table?
- For code migrations: which files import the renamed/changed module?
- For data migrations: how many rows are affected? What is the estimated execution time?

Run: `grep -r "old_name" src/` to find all references.

## STEP 3: MIGRATION STRATEGY

Choose the appropriate strategy:

**Expand-Contract Pattern** (for zero-downtime schema changes):
1. Expand: add new column/API alongside old one
2. Migrate: backfill data, update consumers to use new column/API
3. Contract: remove old column/API after all consumers are migrated

**Big Bang** (only for non-production or feature-flagged changes):
- Single migration, applied at once
- Acceptable only when: dev/staging environment, or behind a feature flag with rollback

**Code Codemods** (for large-scale code changes):
- Write an automated transformation script
- Apply and verify with type-check + tests

## STEP 4: WRITE THE MIGRATION SCRIPT

Generate the migration file using the project's migration framework (Prisma, Knex, Flyway, Alembic, etc.).

Include:
- `up()` — forward migration
- `down()` — rollback migration (every migration must be reversible or explicitly marked irreversible)

## STEP 5: ROLLBACK PROCEDURE

Document exactly how to roll back:
- Run `down()` migration
- Re-deploy previous version
- Verify data integrity after rollback

If the migration is irreversible (destructive), flag it explicitly and require explicit approval before proceeding.

## STEP 6: DOWNTIME ESTIMATE

Estimate migration duration:
- Small tables (<100k rows): seconds, no lock contention
- Medium tables (100k-10M rows): minutes, consider online migration tools
- Large tables (>10M rows): use pg_repack, pt-online-schema-change, or similar

## STEP 7: PRESENT THE PLAN

Output:
- Strategy chosen and why
- Files to change
- Migration script
- Rollback procedure
- Downtime estimate
- Any risks requiring explicit approval

## ANTI-PATTERNS

- Migrations without rollback
- Destructive operations without data backup confirmation
- Running migrations directly on production without staging validation
- Not testing the rollback path before deploying
