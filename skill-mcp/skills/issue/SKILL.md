---
name: issue
description: "Create well-structured GitHub issues with clear descriptions, reproduction steps, and acceptance criteria."
source: community
allowed-tools: "*"
user-invocable: true
---

# Issue Creator

Create well-structured issues (bug reports, feature requests, tasks) with clear descriptions and actionable criteria.

## STEP 1: DETERMINE ISSUE TYPE

Parse $ARGUMENTS for:
- **Bug report**: Something is broken
- **Feature request**: Something new is needed
- **Task**: Work that needs to be done
- **Improvement**: Existing functionality that should be better

## STEP 2: GATHER CONTEXT

Based on the issue type, collect relevant information from the codebase:

### For Bug Reports
- Reproduction steps (from user description or analysis)
- Expected vs. actual behavior
- Relevant code paths and file locations
- Error messages or stack traces
- Environment details

### For Feature Requests
- User story or use case
- Current workarounds (if any)
- Related existing functionality
- Technical constraints or considerations

### For Tasks
- Clear definition of work
- Dependencies on other tasks
- Relevant code locations
- Estimated scope

## STEP 3: WRITE THE ISSUE

Structure the issue with:

**Title**: Clear, specific, searchable (not "fix bug" but "Login form crashes when email contains special characters")

**Description**: Context and details appropriate to the type

**Acceptance Criteria**: Specific, testable conditions that define "done"
- Each criterion is a checkbox item
- Criteria are measurable, not vague
- Include edge cases that should be handled

**Labels**: Suggest appropriate labels (bug, enhancement, good-first-issue, etc.)

## STEP 4: OUTPUT

Present the formatted issue ready to be created via `gh issue create` or pasted into a GitHub issue form.
