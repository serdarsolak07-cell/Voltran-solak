---
name: code-simplification
description: "Structured code simplification: Chesterton's Fence analysis, Rule of 500, complexity metrics, and verification gates."
user-invocable: true
disable-model-invocation: false
source: pandaos
allowed-tools: Read, Write, Edit, Glob, Grep, Bash
---

# Code Simplification

Reduce complexity systematically. Every simplification must prove it understands why the complexity existed before removing it.
## STEP 0: CONFIG

> Project paths and settings are available in your context from `.pandaos/config.yaml`. Use those values. If not present, use the defaults noted in each step.

## STEP 1: IDENTIFY THE TARGET

From $ARGUMENTS, identify what to simplify. If no specific target, scan for complexity hotspots:

### Automated complexity detection:
1. **File size**: Find files exceeding `{max_file_lines}` lines
2. **Function length**: Find functions exceeding `{max_function_lines}` lines
3. **Parameter count**: Find functions with more than `{max_params}` parameters
4. **Nesting depth**: Find code blocks nested deeper than `{max_nesting}` levels
5. **Duplication**: Find copy-pasted patterns (3+ occurrences of similar blocks)

### Manual complexity signals:
- Files that developers avoid touching ("here be dragons")
- Functions with comments like "TODO: refactor", "HACK:", "this is ugly but works"
- Code with excessive conditional branching (>5 if/else or switch cases)
- Functions that mix multiple concerns (fetch + transform + render + error handling)

## STEP 2: CHESTERTON'S FENCE

Before simplifying ANYTHING, answer: **Why does this complexity exist?**

> "Do not remove a fence until you know why it was put there." - G.K. Chesterton

For each piece of complex code:

1. **Read git blame**: Who wrote it, when, and what was the commit message?
2. **Check for related issues/PRs**: Was this complexity added to fix a bug?
3. **Read the tests**: What behavior do the tests protect? (If no tests, that's a finding)
4. **Look for comments**: Does the author explain why?
5. **Trace callers**: Who depends on this exact behavior?

### Document your findings:
```
COMPLEXITY: [describe the complex code]
REASON: [why it exists - from git history, comments, or analysis]
  - Known reason: [specific justification found]
  - OR Unknown reason: [could not determine - proceed with extra caution]
CONSUMERS: [who depends on this behavior]
SIMPLIFICATION SAFE: yes / no / conditional
```

If the reason is unknown and the code has no tests, write tests FIRST before simplifying.

## STEP 3: RULE OF 500

Apply the Rule of 500 to determine simplification priority:

- **500 lines in a file**: Split into focused modules
- **50 lines in a function**: Extract sub-functions
- **5 parameters**: Use an options object or rethink the interface
- **5 levels of nesting**: Use guard clauses, extract helpers, or restructure
- **5 concerns in one module**: Separate into distinct modules

These are guidelines, not absolutes. A 310-line file with clear structure may be fine. A 200-line file with tangled concerns needs simplification.

## STEP 4: STRUCTURED SIMPLIFICATION

Apply simplification techniques in order of safety (safest first):

### Level 1: Cosmetic (zero behavioral change)
- Rename variables and functions to express intent
- Extract magic numbers into named constants
- Remove dead code (unused imports, unreachable branches, commented-out code)
- Reorder functions for readability (public API at top, helpers below)

### Level 2: Structural (same behavior, different shape)
- **Guard clauses**: Replace nested if/else with early returns
- **Extract function**: Pull a named function from an inline block
- **Lookup tables**: Replace switch/if chains with object lookups
- **Template method**: Extract common structure, parameterize differences
- **Options object**: Replace long parameter lists with a typed options object

### Level 3: Architectural (behavior preserved, boundaries change)
- **Split module**: Break a large file into focused modules with clear responsibilities
- **Introduce abstraction**: Create an interface for varying implementations
- **Invert dependency**: Make high-level modules independent of low-level details
- **Remove abstraction**: Delete wrapper/adapter layers that add no value (single-use abstractions)

### Level 4: Behavioral (carefully controlled change)
- **Simplify algorithm**: Replace complex implementation with simpler one (verify equivalence)
- **Remove feature**: Delete unused capabilities (verify no callers)
- **Merge duplicates**: Combine copy-pasted code into shared implementation

## STEP 5: ANTI-RATIONALIZATION CHECK

| Shortcut | Why it fails |
|----------|-------------|
| "This code is ugly, let me rewrite it" | Ugly code that works is better than beautiful code that breaks. Simplify incrementally |
| "I don't understand this, so it must be over-engineered" | You may not understand the constraints it handles. Do Chesterton's Fence first |
| "Let me simplify the whole file while I'm here" | Scope creep. Simplify one concern at a time, verify, commit |
| "The tests are too complex, I'll simplify those too" | Tests document expected behavior. Changing tests and code simultaneously removes your safety net |
| "This abstraction is unnecessary" | Check all callers first. Single-use abstractions are often unnecessary. Multi-use ones are load-bearing |
| "I'll add tests after simplifying" | Write tests BEFORE simplifying. They verify you preserved behavior |

## STEP 6: COMPLEXITY METRICS

Before and after simplification, measure:

| Metric | Before | After | Target |
|--------|--------|-------|--------|
| File line count | ? | ? | < {max_file_lines} |
| Longest function | ? lines | ? lines | < {max_function_lines} |
| Max nesting depth | ? | ? | < {max_nesting} |
| Parameter count (max) | ? | ? | < {max_params} |
| Number of concerns | ? | ? | 1 per module |
| Duplicated blocks | ? | ? | 0 |

If metrics did not improve, the simplification may not be worthwhile.

## STEP 7: VERIFICATION GATES

Each simplification must pass these gates before committing:

### Gate 1: Behavioral equivalence
- All existing tests pass without modification
- If no tests exist, write them BEFORE simplifying and verify they pass before AND after

### Gate 2: Type safety
- `npx tsc --noEmit` passes with no new errors
- No new `any` types, type assertions, or `@ts-ignore` comments

### Gate 3: Consumer compatibility
- All callers of the simplified code still compile and function correctly
- No import path changes that break consumers (or all consumers updated)

### Gate 4: Readability improvement
- A developer unfamiliar with this code would find the simplified version easier to understand
- The code's intent is clearer, not just shorter

### Gate 5: Performance neutral
- No algorithmic regression (O(n) does not become O(n^2))
- No new allocations in hot paths
- No sync I/O introduced on previously async paths

## STEP 8: COMMIT STRATEGY

Commit simplifications in small, reversible steps:

1. **Preparatory commits**: Rename, reorder, extract constants (zero behavioral change)
2. **Structural commits**: Extract functions, split files (same behavior, different shape)
3. **Behavioral commits**: Algorithm changes, feature removal (with test evidence)

Each commit should be independently revertable without breaking the others.

## BEHAVIORAL RULES

1. Always do Chesterton's Fence before removing complexity
2. Write tests before simplifying untested code
3. Measure complexity before and after - gut feel is not enough
4. One concern per commit. Never mix cosmetic and behavioral changes
5. If simplification makes the code harder to understand, undo it
6. Dead code removal is always safe and always welcome
