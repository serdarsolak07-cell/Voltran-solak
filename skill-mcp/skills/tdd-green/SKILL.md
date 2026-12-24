---
name: tdd-green
description: "TDD Green phase: write the minimum implementation to make a failing test pass. No extras."
source: community
allowed-tools: "*"
user-invocable: true
---

# TDD Green Phase

Write the minimum implementation code to make the failing test pass. Nothing more.

## STEP 1: READ THE FAILING TEST

Parse $ARGUMENTS for the test file or function. Read the failing test to understand:
- What function/module/component needs to exist
- What inputs it receives
- What output is expected
- What the current error message is

## STEP 2: IMPLEMENT MINIMALLY

Write the smallest amount of code that makes the test pass:

- If the test expects a function, create the function
- If the test expects a specific return value, return that value
- Do NOT add error handling, edge cases, or optimizations that aren't tested
- Do NOT refactor during the green phase
- It's OK if the implementation is ugly, hardcoded, or naive - that's what refactor is for

Rules:
- Only write code that the test requires
- If you're tempted to add something "while you're at it" - stop. Write a test for it first.
- The goal is speed: failing test to passing test as fast as possible

## STEP 3: RUN THE TEST

Run the test and verify:
- The previously failing test now passes
- No other tests were broken by the new code
- The implementation is genuinely minimal

## STEP 4: REPORT

Confirm the test passes and note:
- What was implemented
- What's intentionally missing (no edge case handling, no optimization)
- Ready for the Refactor phase
