---
name: smart-fix
description: "Diagnose and fix bugs end-to-end: reproduce, identify root cause, implement fix, verify, and prevent regression."
source: community
allowed-tools: "*"
user-invocable: true
---

# Smart Fix

End-to-end bug fixing workflow that goes from symptom to verified fix with regression prevention.

## STEP 1: UNDERSTAND THE BUG

Parse $ARGUMENTS for:
- Bug description, error message, or reproduction steps
- Expected vs. actual behavior
- Environment details (browser, OS, version)

## STEP 2: REPRODUCE

Before fixing anything, confirm the bug:

- Follow the reported reproduction steps
- Identify the minimal conditions to trigger the bug
- Note: if the bug cannot be reproduced, gather more information before proceeding

## STEP 3: DIAGNOSE

Find the root cause:

1. Read the relevant error messages and stack traces
2. Trace the code path that leads to the failure
3. Identify the exact point where behavior diverges from expectation
4. Determine whether this is a logic error, data issue, race condition, or configuration problem
5. Check if the bug exists in other related code paths (is it a pattern or an isolated case?)

## STEP 4: FIX

Implement the fix:

- Address the root cause, not just the symptom
- Keep the fix minimal and focused
- Check that the fix doesn't break other code paths (search for all callers/consumers)
- Add or update input validation if the bug was caused by unexpected input
- Handle edge cases surfaced during diagnosis

## STEP 5: VERIFY

Confirm the fix works:

- Run existing tests
- If no tests cover this case, write a test that would have caught the bug
- Verify the original reproduction steps no longer trigger the bug
- Check for regressions in related functionality

## STEP 6: PREVENT

Document what to watch for:

- If this is a pattern that could recur elsewhere, note where
- Suggest defensive measures (types, validation, assertions) to prevent similar issues
- Recommend any architectural changes that would make this class of bug impossible
