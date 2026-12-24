---
name: git-workflow
description: "Git workflow best practices: trunk-based development, atomic commits, branch naming, and safe history management."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
allowed-tools: Read, Bash, Glob
---

# Git Workflow

A structured approach to version control that keeps history clean, deployments safe, and collaboration smooth.

## CORE PRINCIPLE: TRUNK-BASED DEVELOPMENT

Short-lived feature branches merged frequently into main. No long-lived branches. No branch hierarchies. The longer a branch lives, the harder it is to merge and the more it diverges from reality.

- Feature branches should live < 2 days
- Merge via pull request with at least one review
- Delete branches after merge
- Main branch is always deployable

## STEP 1: BRANCH NAMING

Use a consistent naming convention:

| Type | Pattern | Example |
|------|---------|---------|
| Feature | `feature/short-description` | `feature/user-avatar-upload` |
| Bug fix | `fix/issue-description` | `fix/login-redirect-loop` |
| Refactor | `refactor/what-changed` | `refactor/extract-auth-module` |
| Chore | `chore/what` | `chore/upgrade-vitest` |

Rules:
- Lowercase, hyphens only (no underscores, no slashes beyond the prefix)
- Max 50 characters total
- Descriptive enough to understand without reading the PR

## STEP 2: ATOMIC COMMITS

Each commit is one logical change. The commit-as-save-point pattern:

**Good commits:**
- "Add user avatar upload endpoint" (one feature)
- "Fix redirect loop after OAuth callback" (one bug)
- "Extract auth module from monolithic handler" (one refactor step)

**Bad commits:**
- "WIP" (meaningless)
- "Fix stuff" (vague)
- "Add upload, fix redirect, update deps" (multiple changes)

### Commit Message Format
```
<type>: <what changed and why>

Optional body explaining context that isn't obvious from the diff.
```

Types: `feat`, `fix`, `refactor`, `chore`, `docs`, `test`, `perf`

## STEP 3: COMMIT DISCIPLINE

| Rule | Why |
|------|-----|
| Commit after every completed unit of work | Smaller commits are easier to review, revert, and bisect |
| Never commit broken code to main | Main must always be deployable |
| Commit before starting risky work | Creates a safe rollback point |
| Stage specific files, not `git add .` | Prevents accidentally committing secrets or large binaries |
| Run tests before committing | Catches issues before they enter history |

## STEP 4: SAFE HISTORY MANAGEMENT

**Never rewrite shared history.** Once pushed to a shared branch:
- No `git push --force` (use `--force-with-lease` only when necessary)
- No `git rebase` on shared branches
- No `git reset --hard` without explicit team agreement

**Local-only cleanup is fine:**
- Squash WIP commits before opening a PR
- Reword commit messages before pushing
- Reorder commits for logical flow

## STEP 5: PULL REQUEST FLOW

1. Create branch from latest main
2. Make atomic commits as you work
3. Push and open PR with clear title and description
4. Address review feedback in new commits (don't force-push during review)
5. Merge via GitHub PR (not `git merge` locally) to keep PR status clean
6. Delete branch after merge

## ANTI-RATIONALIZATION TABLE

| Shortcut | Why It Fails | Do This Instead |
|----------|-------------|-----------------|
| "I'll clean up the history later" | You won't. The PR ships with 47 WIP commits | Commit atomically from the start |
| "Force-push is fine, I'm the only one on this branch" | CI, bots, and reviewers may have fetched your branch | Use `--force-with-lease` if you must |
| "I'll just commit everything together at the end" | One giant commit is impossible to review or bisect | Commit after each logical step |
| "Main is broken but I'll fix it in the next commit" | Others pull a broken main and waste time debugging your mess | Fix or revert before pushing |

## VERIFICATION GATE

| Check | Status |
|-------|--------|
| Branch name follows convention | |
| Each commit is one logical change | |
| No WIP or meaningless commit messages | |
| Tests pass before each push | |
| PR merged via GitHub (not local merge) | |
| Branch deleted after merge | |
