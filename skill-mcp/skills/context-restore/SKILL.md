---
name: context-restore
description: "Restore development context from a saved file: reload task state, decisions, and next steps to resume work."
source: community
allowed-tools: "*"
user-invocable: true
---

# Context Restore

Restore previously saved development context to resume work seamlessly.

## STEP 1: FIND CONTEXT

Look for saved context:

- Check for `.context.md` in the project root or current directory
- Check for context files specified in $ARGUMENTS
- If multiple context files exist, present the most recent one

## STEP 2: READ AND PRESENT

Read the context file and present a summary:

- **Task**: What was being worked on
- **Progress**: What's already done
- **Key Decisions**: Important choices already made (so they aren't re-debated)
- **Open Items**: What still needs to be done
- **Next Steps**: Where to pick up

## STEP 3: VERIFY CURRENT STATE

Compare the saved context against the current codebase state:

- Is the branch still the same?
- Have any of the key files changed since the context was saved?
- Are the uncommitted changes still present, or were they committed/discarded?
- Has anyone else made changes that affect the saved context?

## STEP 4: RECOMMEND

Based on the comparison, suggest:

- Whether to continue from the saved next steps
- Whether any decisions need revisiting due to changed circumstances
- The specific first action to take right now
