---
name: error-trace
description: "Trace errors to root cause: parse stack traces, follow call chains, identify the exact origin of failures."
source: community
allowed-tools: "*"
user-invocable: true
---

# Error Trace

Trace an error from its symptoms to its root cause by following stack traces, call chains, and data flow.

## STEP 1: CAPTURE THE ERROR

Parse $ARGUMENTS for:
- Error message, stack trace, or log output
- The context in which the error occurs (what the user was doing)
- Whether the error is consistent or intermittent

## STEP 2: PARSE THE STACK TRACE

If a stack trace is available:

1. Identify the **throw site** (top of the stack) - where the error was created
2. Identify the **trigger site** (entry point in application code) - what started the chain
3. Trace through each frame, noting:
   - Which frames are application code vs. library/framework code
   - Where data transforms happen between frames
   - Where async boundaries exist (Promise, setTimeout, event handlers)

## STEP 3: TRACE THE DATA FLOW

Starting from the throw site, work backwards:

- What value caused the error? (null, undefined, wrong type, out of range)
- Where did that value come from? (function parameter, API response, state, config)
- Where was it last valid? (the point where it became corrupted or missing)
- What happened between "last valid" and "error"?

Read the relevant source files to trace the complete flow.

## STEP 4: IDENTIFY ROOT CAUSE

Categorize the root cause:

- **Missing validation**: Input not checked before use
- **Race condition**: Timing-dependent state corruption
- **State management**: Stale, orphaned, or inconsistent state
- **API contract violation**: Caller/callee disagree on types or behavior
- **Configuration error**: Wrong env var, missing config, wrong mode
- **Resource exhaustion**: Memory, connections, file handles
- **Dependency issue**: Library bug, version mismatch, breaking change

## STEP 5: REPORT

Present findings:
1. **Error**: The exact error and where it occurs
2. **Root cause**: What actually went wrong and where
3. **Data flow**: The path from root cause to visible error
4. **Fix**: Recommended change with specific file and line references
5. **Prevention**: How to prevent similar errors (types, validation, tests)
