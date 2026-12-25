---
name: refactor-clean
description: "Structured code simplification: Chesterton's Fence analysis, complexity reduction, and safe incremental refactoring."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
allowed-tools: Read, Grep, Glob, Edit, Bash
---

# Code Simplification & Refactoring

A disciplined approach to reducing complexity without breaking existing behavior. Every removal must be justified; every change must be verified.

## ABSOLUTE RULE: CHESTERTON'S FENCE

Before removing or changing any code, understand WHY it exists. If you cannot explain the reason for a piece of code, you do not have permission to remove it. The code may look unnecessary, but it might be handling an edge case, working around a framework bug, or preventing a race condition.

Steps before removing code:
1. Read the git blame to understand when and why it was added
2. Read the commit message and any linked issues
3. Search for comments explaining the rationale
4. If still unclear, document your uncertainty and ask

## STEP 1: IDENTIFY TARGETS

Parse $ARGUMENTS for specific files or modules, or scan for complexity signals:

**Rule of 500:** Functions > 500 lines need splitting. No exceptions.
**Rule of 300:** Files > 300 lines deserve scrutiny. Can they be logically split?
**Rule of 50:** Functions > 50 lines are candidates for extraction.

Run complexity analysis:
```bash
# Find large files
find src -name "*.ts" -o -name "*.tsx" | xargs wc -l | sort -rn | head -20
# Find deeply nested code (rough heuristic)
grep -rn "^\s\{16,\}" src --include="*.ts" --include="*.tsx" | head -20
```

## STEP 2: CLASSIFY COMPLEXITY

For each target, classify the type of complexity:

| Type | Signal | Approach |
|------|--------|----------|
| **Essential** | Domain logic that must exist | Clarify, don't simplify |
| **Accidental** | Complexity from poor structure, not domain needs | Refactor aggressively |
| **Historical** | Workarounds for bugs that may be fixed | Verify the bug still exists, then remove |
| **Defensive** | Guards against edge cases | Keep unless provably unreachable |

Only refactor accidental and verified-historical complexity.

## STEP 3: PLAN THE REFACTOR

Break the refactor into atomic steps. Each step must:
- Be independently committable
- Leave all tests passing
- Not change observable behavior

Common refactoring moves:
1. **Extract function** - Pull a block into a named function (clarifies intent)
2. **Extract module** - Move related functions to their own file
3. **Inline abstraction** - Remove a wrapper that adds no value (single caller)
4. **Replace conditional with polymorphism** - When switch/if chains map to distinct behaviors
5. **Introduce lookup table** - Replace switch chains with a data-driven map

## STEP 4: EXECUTE INCREMENTALLY

For each refactoring step:
1. Make the structural change (move, rename, extract)
2. Run the full test suite
3. Commit with a descriptive message
4. Move to the next step

Never combine multiple refactoring moves in one commit. If something breaks, you need to know exactly which move caused it.

## STEP 5: VERIFY

After all steps complete:
- Run the full test suite
- Compare behavior before and after (same inputs should produce same outputs)
- Check that no public API signatures changed unintentionally
- Verify file sizes are within limits (300 lines for files, 50 for functions)

## ANTI-RATIONALIZATION TABLE

| Shortcut | Why It Fails | Do This Instead |
|----------|-------------|-----------------|
| "This code is ugly, let me rewrite it" | Rewrites lose battle-tested edge case handling | Refactor incrementally, preserving behavior |
| "Nobody uses this function" | Search for dynamic references, reflection, string-based lookups | `grep -r` the function name across the entire codebase |
| "This abstraction is over-engineered" | It may be handling cases you haven't discovered yet | Read git blame, understand history, then decide |
| "I'll refactor everything at once for consistency" | Big-bang refactors have a high failure rate | One file, one function, one commit at a time |
| "The tests will catch any issues" | Tests don't cover every edge case, especially undocumented ones | Manual verification of critical paths after refactoring |

## VERIFICATION GATE

| Check | Status |
|-------|--------|
| Understood WHY each removed/changed piece of code existed | |
| Each step committed independently with tests passing | |
| No public API signatures changed unintentionally | |
| File and function size limits respected post-refactor | |
| Observable behavior unchanged (same inputs, same outputs) | |
