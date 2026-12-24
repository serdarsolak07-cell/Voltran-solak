---
name: context-save
description: "Save development context to a file: current task, decisions made, open questions, and next steps for resumption."
source: community
allowed-tools: "*"
user-invocable: true
---

# Context Save

Capture the current development context so work can be resumed later without losing progress or decisions.

## STEP 1: CAPTURE STATE

Analyze the current working state:

- Current branch and its purpose
- Recent commits and what they accomplished
- Uncommitted changes and what they represent
- Open files and areas of focus
- Current task or feature being worked on

## STEP 2: CAPTURE DECISIONS

Document decisions made during this session:

- Technical approaches chosen and why
- Alternatives considered and why they were rejected
- Assumptions made
- Trade-offs accepted

## STEP 3: CAPTURE OPEN ITEMS

List what's unfinished:

- Tasks started but not completed
- Known issues or bugs found during work
- Questions that need answers
- Dependencies waiting on external input

## STEP 4: WRITE CONTEXT FILE

Write a `.context.md` file (or append to an existing one) with:

```markdown
# Development Context - [Date]

## Current Task
[What you're working on and its goal]

## Progress
- [What's been done so far]

## Decisions
- [Decision]: [Rationale]

## Open Items
- [ ] [Unfinished task or question]

## Next Steps
1. [First thing to do when resuming]
2. [Second thing]

## Key Files
- [File paths relevant to this work]
```

## STEP 5: CONFIRM

Verify the context file captures everything needed to resume work cold, without any conversation history.
