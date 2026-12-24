---
name: onboard
description: "Generate a codebase onboarding guide: architecture overview, key patterns, entry points, and development workflow."
source: community
allowed-tools: "*"
user-invocable: true
---

# Codebase Onboarding

Generate a comprehensive onboarding guide for a new developer joining the project. Analyzes the codebase to explain architecture, patterns, and workflows.

## STEP 1: PROJECT OVERVIEW

Analyze the project structure to determine:

- **What it is**: Product/service type, tech stack, deployment model
- **Architecture**: Monolith, microservices, monorepo, client-server, etc.
- **Languages and frameworks**: Primary and secondary
- **Key dependencies**: Libraries and services it relies on

## STEP 2: DIRECTORY STRUCTURE

Map the project's directory structure and explain:

- Where source code lives and how it's organized
- Where tests live and what testing frameworks are used
- Configuration files and what they control
- Build artifacts and output directories
- Scripts and automation

## STEP 3: KEY PATTERNS

Identify and explain the project's core patterns:

- State management approach
- Data flow (request lifecycle, event handling)
- Error handling conventions
- Authentication and authorization model
- API patterns (REST, GraphQL, RPC)
- Database access patterns
- Shared utilities and helpers

## STEP 4: ENTRY POINTS

Identify where a new developer should start reading:

- Application entry point(s)
- Request/event handling chain
- Core business logic modules
- The most-changed files (likely the most important)

## STEP 5: DEVELOPMENT WORKFLOW

Document the day-to-day workflow:

- How to set up the dev environment
- How to run the app locally
- How to run tests
- How to create and submit changes
- Common gotchas and troubleshooting tips

## STEP 6: OUTPUT

Present the onboarding guide as a clear, structured document with sections a new developer can reference repeatedly.
