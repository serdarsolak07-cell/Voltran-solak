---
name: standup-notes
description: "Generate standup notes from recent git activity: what was done, what's in progress, and any blockers."
source: community
allowed-tools: "*"
user-invocable: true
---

# Standup Notes Generator

Generate daily standup notes by analyzing recent git activity, open branches, and work-in-progress changes.

## STEP 1: GATHER ACTIVITY

Analyze recent development activity:

- Git commits from the last 24 hours (or since last standup)
- Currently checked-out branch and its purpose
- Open pull requests and their status
- Uncommitted changes (staged and unstaged)
- Recently modified files

## STEP 2: CATEGORIZE

Organize findings into standup categories:

### Done (Yesterday)
- Completed features, fixes, or tasks based on merged PRs and commits
- Summarize by intent, not by commit message (group related commits)

### In Progress (Today)
- Current branch work and its goal
- Open PRs awaiting review
- Uncommitted work-in-progress

### Blockers
- Merge conflicts
- Failing tests or CI
- Dependencies on other work
- Questions or decisions needed

## STEP 3: FORMAT

Present notes in a concise format suitable for standup:

```
**Done:**
- Implemented user search with fuzzy matching (#123)
- Fixed pagination bug on dashboard

**In Progress:**
- Working on email notification preferences (branch: feature/notifications)
- PR #125 awaiting review

**Blockers:**
- None
```

Keep each item to one line. Focus on what matters to the team, not implementation details.
