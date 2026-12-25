---
name: supabase-postgres
description: "Supabase and Postgres workflows: schema design, RLS policies, migrations, Edge Functions, and query optimization."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: supabase
allowed-tools: Read, Bash, Write, Glob
---

# Supabase / Postgres Workflows

End-to-end Supabase and Postgres workflows covering schema design, RLS, migrations, and query optimization.

## STEP 1: UNDERSTAND THE TASK

Parse $ARGUMENTS for the specific workflow:
- `schema [table-name]` — design or update a table schema
- `rls [table-name]` — write Row Level Security policies
- `migrate [description]` — create a migration
- `query [description]` — write or optimize a query
- `edge-function [name]` — scaffold a Supabase Edge Function
- `index [table]` — audit and add missing indexes

## STEP 2: SCHEMA DESIGN

When designing a schema:
- Use `uuid` (default `gen_random_uuid()`) for primary keys
- Use `timestamptz` for all timestamps — never `timestamp` without timezone
- Add `created_at timestamptz default now()` and `updated_at timestamptz default now()` to every table
- Foreign keys must have explicit `ON DELETE` behavior (CASCADE, SET NULL, or RESTRICT — never default)
- Add `NOT NULL` constraints where the column is always required
- Use `check` constraints for column-level validation

## STEP 3: ROW LEVEL SECURITY

For every table with user data, enable RLS and write policies:
- `ALTER TABLE table_name ENABLE ROW LEVEL SECURITY;`
- Write explicit policies for: SELECT, INSERT, UPDATE, DELETE
- Reference `auth.uid()` for user-scoped rows
- Test policies with `SET ROLE authenticated; SET request.jwt.claims TO '{"sub": "user-id"}';`
- Never rely on application-layer filtering alone — RLS is the safety net

## STEP 4: MIGRATIONS

Generate migration SQL with:
- Clear, descriptive filename: `YYYYMMDD_description.sql`
- Idempotent where possible (`CREATE TABLE IF NOT EXISTS`, `CREATE INDEX IF NOT EXISTS`)
- Explicit `BEGIN`/`COMMIT` for transactional safety
- Include rollback SQL in a comment block at the bottom

## STEP 5: QUERY OPTIMIZATION

For slow queries:
1. Run `EXPLAIN ANALYZE` on the query
2. Identify sequential scans on large tables
3. Add indexes for columns used in WHERE, JOIN ON, ORDER BY
4. Use `LIMIT` and cursor-based pagination for large result sets
5. Avoid `SELECT *` — specify columns explicitly

## STEP 6: EDGE FUNCTIONS

For Supabase Edge Functions (Deno):
- Use the Supabase client initialized with `SUPABASE_SERVICE_ROLE_KEY` for admin operations
- Validate all inputs with Zod
- Return proper HTTP status codes
- Handle CORS for browser-callable functions

## ANTI-PATTERNS

- Tables without RLS in production
- Using `timestamp` instead of `timestamptz`
- `SELECT *` in production queries
- N+1 queries — use joins or batch fetches
- Migrations without rollback instructions
- Service role key exposed to the client
