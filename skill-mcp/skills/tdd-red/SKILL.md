---
name: tdd-red
description: "TDD Red phase: write a failing test that defines the expected behavior before any implementation."
source: community
allowed-tools: "*"
user-invocable: true
---

# TDD Red Phase

Write a failing test that precisely defines the expected behavior. No implementation code.

## STEP 1: UNDERSTAND THE REQUIREMENT

Parse $ARGUMENTS for:
- The feature or behavior to test
- The module, function, or component under test
- Expected inputs and outputs
- Edge cases to cover

## STEP 2: CHOOSE TEST STRATEGY

Based on the requirement:
- **Unit test**: Isolated function/component behavior
- **Integration test**: Multiple modules working together
- **API test**: HTTP endpoint behavior
- **Component test**: UI component rendering and interaction

Determine the testing framework already in use (Jest, Vitest, Mocha, pytest, etc.) by scanning the project.

## STEP 3: WRITE THE FAILING TEST

Write a test that:

1. **Describes the behavior clearly** in the test name (e.g., `it('returns empty array when no results match the filter')`)
2. **Sets up the minimum necessary context** (arrange)
3. **Calls the function/API/component** (act)
4. **Asserts the expected outcome** (assert)

Rules:
- The test MUST fail when run (because the implementation doesn't exist yet)
- The test must fail for the RIGHT reason (missing function, wrong return value - NOT a syntax error)
- One test, one behavior - don't test multiple things in one test
- Use descriptive assertion messages

## STEP 4: VERIFY THE TEST FAILS

Run the test and confirm:
- It fails with a clear, expected error
- The error message tells you exactly what's missing
- The test would pass if the behavior were correctly implemented

Report the failing test and the error message. The next step is the Green phase (implementation).
