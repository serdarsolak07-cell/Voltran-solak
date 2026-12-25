---
name: tdd-cycle
description: "Run a full TDD cycle: Red (failing test), Green (minimal implementation), Refactor (clean up). Repeatable workflow."
source: community
allowed-tools: "*"
user-invocable: true
---

# TDD Full Cycle

Run a complete Test-Driven Development cycle: Red, Green, Refactor. This is a workflow that chains the three TDD phases.

## PHASE 1: RED - Write Failing Test

Parse $ARGUMENTS for the feature or behavior to implement.

1. Write a test that describes the expected behavior
2. The test name must clearly state what is being tested
3. Run the test - it MUST fail
4. Verify it fails for the right reason (missing implementation, not syntax error)

## PHASE 2: GREEN - Make It Pass

1. Write the minimum implementation to make the test pass
2. Do NOT over-engineer or add untested behavior
3. Run the test - it MUST pass
4. Verify no other tests broke

## PHASE 3: REFACTOR - Clean Up

1. Review the implementation for code smells
2. Improve naming, extract helpers, simplify logic
3. Run tests after each change - they MUST stay green
4. Align with project conventions

## REPEAT

After completing one cycle:
- Identify the next behavior to test
- Start a new Red phase
- Continue until the feature is complete

## RULES

- Never skip the Red phase (writing the test first is the whole point)
- Never add behavior without a test driving it
- Never refactor with failing tests
- Keep cycles small (10-15 minutes each)
- Each cycle adds exactly one behavior
