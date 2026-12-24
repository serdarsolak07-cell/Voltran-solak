---
name: focused-fix
description: "Apply a minimal, focused fix: change only what's needed, verify no side effects, and explain the reasoning."
source: community
allowed-tools: "*"
user-invocable: true
---

# Focused Fix

Apply the smallest possible fix to resolve an issue without introducing unrelated changes.

## STEP 1: UNDERSTAND THE ISSUE

Parse $ARGUMENTS for:
- The bug, error, or issue to fix
- Where it occurs (file, function, line)
- Expected vs. actual behavior

## STEP 2: LOCATE THE PROBLEM

Find the exact source of the issue:

- Read the relevant code
- Identify the specific line(s) causing the problem
- Understand why the current code fails
- Check if the same pattern exists elsewhere (could this bug exist in other places?)

## STEP 3: DESIGN THE FIX

Plan the smallest change that resolves the issue:

- What exactly needs to change?
- Why does this fix work?
- What does this NOT change? (explicitly note what's left alone)
- Could this fix break anything else?

### Rules
- Change only what's necessary to fix the issue
- Do not refactor, restyle, or "improve" surrounding code
- Do not add features alongside the fix
- If you see other issues while fixing, note them but don't fix them now

## STEP 4: APPLY THE FIX

Make the change:
- Modify only the necessary lines
- Keep the diff as small as possible
- Preserve existing code style and formatting

## STEP 5: VERIFY

Confirm the fix works:
- The original issue is resolved
- No new errors or warnings introduced
- Existing tests still pass
- The fix handles edge cases of the original issue

## STEP 6: EXPLAIN

Provide:
- What was wrong (root cause)
- What was changed (the fix)
- Why this fix is correct and minimal
- Any related issues noticed but not addressed
