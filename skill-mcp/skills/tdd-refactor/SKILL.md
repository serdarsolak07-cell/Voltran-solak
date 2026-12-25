---
name: tdd-refactor
description: "TDD Refactor phase: clean up the implementation while keeping all tests green. Improve without changing behavior."
source: community
allowed-tools: "*"
user-invocable: true
---

# TDD Refactor Phase

Clean up the implementation code while keeping all tests passing. Improve structure, naming, and clarity without changing behavior.

## STEP 1: REVIEW THE CODE

Read the current implementation that was written in the Green phase. Identify:

- Duplication that can be extracted
- Poor variable/function names
- Overly complex logic that can be simplified
- Missing abstractions
- Code that doesn't follow project conventions

## STEP 2: REFACTOR

Apply improvements one at a time:

1. **Rename** for clarity
2. **Extract** repeated logic into functions
3. **Simplify** conditionals and control flow
4. **Align** with project patterns and conventions
5. **Remove** any dead code or unnecessary complexity

Rules:
- Run tests after each refactoring step
- If a test fails, undo the last change and try a different approach
- Do NOT change behavior - only structure and clarity
- Do NOT add new features during refactoring

## STEP 3: VERIFY

After all refactoring:
- All existing tests still pass
- The code is cleaner and more maintainable
- No behavioral changes were introduced
- The code follows project conventions

## STEP 4: REPORT

Summarize:
- What was refactored and why
- Before/after comparison of key changes
- Confidence that behavior is unchanged (tests still pass)
- Suggestion for the next Red phase (what test to write next)
