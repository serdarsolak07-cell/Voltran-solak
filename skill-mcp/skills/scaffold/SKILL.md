---
name: scaffold
description: "Scaffold a new project, feature, or component using existing patterns. Reads the codebase conventions and generates consistent boilerplate."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
allowed-tools: Read, Grep, Glob, Write, Bash
---

# Scaffold

Generate consistent project or component scaffolding by reading existing patterns first, then producing new files that match them exactly.

## STEP 1: READ THE SCOPE

Parse $ARGUMENTS to determine what to scaffold. Examples:
- `component AuthForm` — a React component
- `page /dashboard/reports` — a Next.js page
- `api-route /api/invoices` — an API route
- `feature notifications` — a full feature (store, component, route)
- `project node-service` — a new standalone project

If the scope is ambiguous, ask one clarifying question before proceeding.

## STEP 2: STUDY EXISTING PATTERNS

Before writing a single line, read 2-3 existing examples of the same type:
- Naming conventions (kebab-case files, PascalCase components?)
- Import patterns (barrel exports, path aliases, relative imports?)
- File structure (co-located tests, separate directories?)
- Error handling patterns (Result type, try-catch, error boundaries?)
- TypeScript patterns (interfaces vs types, strict generics?)

Do not invent patterns. Match what exists.

## STEP 3: GENERATE FILES

Create all necessary files for the scaffolded unit:
- Source file with correct naming and location
- Test file (co-located or in test directory per project convention)
- Type definitions if new types are needed
- Index/barrel export if the project uses them

Every generated file must be immediately compilable with no TypeScript errors.

## STEP 4: VERIFY

Run the project's type-check command (`npx tsc --noEmit` or equivalent). Fix any errors before finishing.

If the project has a linter, run it. If it has a test runner, run the new tests.

## ANTI-PATTERNS

- Inventing patterns not present in the codebase
- Generating files without reading existing examples first
- Leaving placeholder comments or TODO stubs
- Creating files that don't type-check
- Adding functionality beyond the requested scaffold
