---
name: git-push
description: "Safely push changes: verify remote state, check for conflicts, and push with appropriate flags."
source: community
allowed-tools: "*"
user-invocable: true
---

# Git Push Helper

Safely push local commits to the remote repository with pre-flight checks.

## STEP 1: PRE-FLIGHT CHECKS

Before pushing, verify:

- Current branch name and tracking remote
- Local commits not yet pushed (`git log @{upstream}..HEAD`)
- Whether the remote has new commits we haven't pulled (`git fetch` then compare)
- Whether there are uncommitted changes that should be committed first
- Whether the branch has an upstream tracking branch set

## STEP 2: HANDLE CONFLICTS

If the remote has diverged:

- **Option A**: Pull with rebase (`git pull --rebase`) to maintain linear history
- **Option B**: Pull with merge if the team uses merge commits
- Resolve any conflicts if they arise
- Never force-push without explicit user permission

## STEP 3: PUSH

Push with appropriate flags:

- First push of a new branch: `git push -u origin branch-name`
- Subsequent pushes: `git push`
- Never use `--force` without explicit user request and confirmation of consequences

## STEP 4: VERIFY

After pushing:

- Confirm the push succeeded
- Show the remote URL for reference
- If this is a feature branch, suggest creating a PR if one doesn't exist
- Show the number of commits pushed

## STEP 5: REPORT

Summary:
- Branch pushed and remote URL
- Number of commits pushed
- Any next steps (create PR, notify reviewers)
