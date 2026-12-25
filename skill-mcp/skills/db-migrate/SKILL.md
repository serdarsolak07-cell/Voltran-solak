---
name: db-migrate
description: "Plan and execute database migrations: schema changes, data migrations, rollback plans, and zero-downtime strategies."
source: community
allowed-tools: "*"
user-invocable: true
---

# Database Migration

Plan and execute database schema changes and data migrations safely with rollback strategies.

## STEP 1: UNDERSTAND THE MIGRATION

Parse $ARGUMENTS for:
- What schema change is needed (add/modify/drop table, column, index, constraint)
- Whether data migration is needed (transform existing data)
- The database system (PostgreSQL, MySQL, SQLite, MongoDB, etc.)
- The migration tool in use (Prisma, Drizzle, Knex, Alembic, Rails, raw SQL)
- Whether zero-downtime is required

## STEP 2: ANALYZE IMPACT

Before writing any migration:

- **Dependencies**: What queries, ORM models, or application code reference the affected tables/columns?
- **Data volume**: How many rows will be affected? Will this lock tables?
- **Indexes**: Will existing indexes need updating? Will new ones be needed?
- **Constraints**: Will foreign keys, unique constraints, or check constraints be affected?
- **Rollback complexity**: Can this migration be safely reversed?

## STEP 3: PLAN THE MIGRATION

### For Schema Changes
- Write the forward migration (up)
- Write the rollback migration (down)
- If zero-downtime is required, use the expand-contract pattern:
  1. Add new column/table (expand)
  2. Dual-write to both old and new
  3. Backfill historical data
  4. Switch reads to new
  5. Remove old column/table (contract)

### For Data Migrations
- Process in batches to avoid long locks
- Add progress tracking (processed count, estimated remaining)
- Handle failures gracefully (resume from last successful batch)
- Validate data integrity after migration

## STEP 4: IMPLEMENT

Write the migration files following the project's conventions:

- Use the project's migration tool and naming conventions
- Include both up and down migrations
- Add comments explaining non-obvious changes
- Include data validation queries

## STEP 5: TEST

Before running in production:

- Run migration on a copy of production data
- Verify the rollback works cleanly
- Check query performance after migration (EXPLAIN ANALYZE)
- Test application code against the new schema
- Estimate execution time on production data volume

## STEP 6: EXECUTE CHECKLIST

Provide a pre-flight checklist:
- [ ] Backup taken
- [ ] Migration tested on staging
- [ ] Rollback tested
- [ ] Application code compatible with both old and new schema
- [ ] Monitoring in place for migration duration
- [ ] Communication sent to stakeholders
