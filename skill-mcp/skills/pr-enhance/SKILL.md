---
name: pr-enhance
description: "Enhance pull requests: improve descriptions, add context, suggest better titles, and ensure review readiness."
source: community
allowed-tools: "*"
user-invocable: true
---

# PR Enhance

Improve pull request quality by enhancing descriptions, adding context, and ensuring the PR is ready for review.

## STEP 1: ANALYZE THE CHANGES

Parse $ARGUMENTS for a PR number or branch name. If not specified, analyze the current branch's diff against the base branch.

- Read the full diff to understand all changes
- Identify the type of change (feature, bugfix, refactor, dependency update)
- List all files changed and categorize them (source, tests, config, docs)
- Understand the scope and impact of the changes

## STEP 2: GENERATE PR DESCRIPTION

Create a structured PR description:

### Title
- Under 70 characters
- Format: `type: concise description` (e.g., "fix: prevent crash on empty input")
- Use imperative mood

### Summary
- 2-4 sentences explaining what changed and why
- Link to relevant issue if one exists
- Call out any breaking changes or migration steps

### Changes
- Bullet list of specific changes, grouped by area
- Focus on what the reviewer needs to understand, not line-by-line diffs

### Testing
- How were these changes tested?
- What should the reviewer test manually?
- Are there edge cases to verify?

## STEP 3: ADD REVIEW GUIDANCE

Help reviewers by:
- Highlighting the most important files to review first
- Noting any tricky or non-obvious changes
- Pointing out areas where reviewer feedback is specifically wanted
- Flagging any temporary or follow-up work

## STEP 4: CHECK READINESS

Verify the PR is ready for review:
- [ ] All tests pass
- [ ] No unrelated changes included
- [ ] Commit messages are clean and descriptive
- [ ] Documentation is updated if needed
- [ ] No debug code, console.logs, or TODOs left behind
