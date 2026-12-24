---
name: deprecation-and-migration
description: "Code-as-liability deprecation: compulsory vs advisory patterns, migration strategies, and zombie code removal."
user-invocable: true
disable-model-invocation: false
source: pandaos
allowed-tools: Read, Write, Edit, Glob, Grep, Bash
---

# Deprecation & Migration

Treat code as a liability, not an asset. Every line of code has a maintenance cost. Deprecation is the discipline of removing code that no longer earns its keep.
## STEP 0: CONFIG

> Project paths and settings are available in your context from `.pandaos/config.yaml`. Use those values. If not present, use the defaults noted in each step.

## STEP 1: IDENTIFY DEPRECATION CANDIDATES

From $ARGUMENTS, or by scanning the codebase, identify code that should be deprecated:

### Signals of code that has outlived its purpose:
1. **Unused exports**: Functions/types exported but never imported elsewhere
2. **Dead feature flags**: Flags that are always on or always off
3. **Compatibility shims**: Code that handles a case that no longer exists
4. **Superseded implementations**: Old version kept alongside new version "just in case"
5. **Copy-pasted alternatives**: Multiple implementations of the same thing
6. **TODO/HACK comments**: Temporary code that became permanent
7. **Commented-out code**: Code preserved in comments instead of version control

### Automated detection:
```bash
# Find unused exports
grep -rn "export " src/ | while read line; do
  symbol=$(echo "$line" | grep -oP '(?<=export (?:const|function|class|type|interface) )\w+')
  if [ -n "$symbol" ]; then
    count=$(grep -rn "$symbol" src/ | wc -l)
    if [ "$count" -le 1 ]; then echo "UNUSED: $line"; fi
  fi
done
```

## STEP 2: CLASSIFY DEPRECATION TYPE

Each deprecation candidate falls into one of two categories:

### Compulsory deprecation (forced migration)
The deprecated code WILL be removed on a specific date. Callers MUST migrate.

Use when:
- The deprecated code has a security vulnerability
- The deprecated code blocks a required architectural change
- The old and new versions cannot coexist long-term (maintenance burden too high)
- The number of callers is small and known

### Advisory deprecation (encouraged migration)
The deprecated code is marked but not scheduled for removal. Callers SHOULD migrate.

Use when:
- The replacement is better but the old version still works
- Many callers exist and migration is expensive
- The old version has no active bugs or security issues
- Removing it would break backward compatibility with no clear benefit

### Anti-rationalization check:

| Shortcut | Why it fails |
|----------|-------------|
| "Let's just delete it" | Callers break silently. Always trace consumers first |
| "Mark it deprecated and move on" | Advisory deprecation without a migration guide is decoration, not deprecation |
| "We'll migrate callers eventually" | "Eventually" means "never". Set a date or accept it stays |
| "Nobody uses this anymore" | Verify with grep/search, not assumption. One caller in an edge case breaks one user |
| "The tests still pass after removal" | Tests may not cover the deprecated path. Check runtime usage, not just test coverage |
| "Keep it around just in case" | That's how zombie code accumulates. If it's not used in 6 months, it won't be used |

## STEP 3: TRACE ALL CONSUMERS

Before deprecating, find every consumer:

1. **Direct imports**: `grep -rn "import.*{symbolName}" src/`
2. **Dynamic references**: String-based lookups, reflection, config files
3. **External consumers**: Published packages, API clients, plugin systems
4. **Test dependencies**: Tests that use the deprecated code (must also be migrated)
5. **Documentation references**: Docs, comments, READMEs that reference the deprecated code

Document the consumer map:
```
DEPRECATED: [symbol/file/API]
CONSUMERS:
  - src/renderer/components/Foo.tsx (line 42) — uses deprecated method
  - src/main/session/bar.ts (line 100) — imports deprecated type
  - tests/foo.test.ts (line 20) — tests deprecated behavior
EXTERNAL: none / [list external consumers]
```

## STEP 4: WRITE MIGRATION GUIDE

For each deprecation, write a migration guide:

```markdown
Path: {migration_guides_path}/migrate-{old-name}-to-{new-name}.md

# Migration: [Old] to [New]

## Why
[One paragraph: why the old version is being deprecated]

## Timeline
- Deprecated: [date]
- Removal: [date or "advisory - no removal date"]

## Before (deprecated)
```typescript
// Old usage
import { oldFunction } from './old-module'
const result = oldFunction(a, b, c)
```

## After (recommended)
```typescript
// New usage
import { newFunction } from './new-module'
const result = newFunction({ a, b, c })
```

## Migration steps
1. [Step-by-step instructions]
2. [Each step independently verifiable]

## Breaking changes
- [List any behavioral differences between old and new]

## FAQ
- Q: [Common question]
  A: [Answer]
```

## STEP 5: IMPLEMENT DEPRECATION MARKERS

Add deprecation markers to the code:

### For TypeScript:
```typescript
/**
 * @deprecated Use `newFunction` instead. See migration guide:
 * .pandaos/migrations/migrate-old-to-new.md
 * Removal: 2026-06-01 (compulsory) | No removal date (advisory)
 */
export function oldFunction(...) { ... }
```

### For entire files:
Add a comment at the top:
```typescript
/**
 * @deprecated This entire module is deprecated.
 * Use `./new-module.ts` instead.
 * Migration: .pandaos/migrations/migrate-old-to-new.md
 */
```

### For config/settings:
```typescript
interface Settings {
  /** @deprecated Use `pluginLoadMode` instead */
  pluginMCPDisabled?: Record<string, boolean>
}
```

## STEP 6: ZOMBIE CODE REMOVAL

For compulsory deprecations past their removal date, or advisory deprecations with zero consumers:

### Removal process:
1. **Verify zero consumers**: Search again. Dynamic references can hide.
2. **Remove the code**: Delete files, remove exports, clean up imports
3. **Update tests**: Remove tests for deprecated behavior, ensure remaining tests pass
4. **Update docs**: Remove references to deprecated code
5. **Clean up migration guide**: Move to an archive or delete

### Zombie code patterns to hunt:
- Feature flags that are always on (the flag check is dead code)
- Error handling for conditions that cannot occur after a migration
- Adapter/shim layers for systems that were replaced
- Backward compatibility code for versions no longer supported
- CSS classes not referenced by any component
- Translation keys not used by any UI

## STEP 7: DEPRECATION LOG

Maintain a deprecation log at `{deprecation_log_path}/deprecation-log.md`:

```markdown
# Deprecation Log

| Symbol/File | Type | Deprecated | Removal | Migration Guide | Status |
|-------------|------|-----------|---------|----------------|--------|
| oldFunction | compulsory | 2026-04-01 | 2026-06-01 | migrate-old-to-new.md | active |
| legacyShim | advisory | 2026-03-15 | n/a | migrate-shim.md | 0 consumers |
```

## STEP 8: VERIFICATION GATES

Before completing a deprecation cycle:

- [ ] All consumers identified and documented
- [ ] Migration guide written with before/after examples
- [ ] Deprecation markers added to code with JSDoc comments
- [ ] Timeline set (compulsory) or status tracked (advisory)
- [ ] Tests updated to cover both old and new paths during transition
- [ ] No circular dependencies between old and new code
- [ ] Deprecation log updated

Before completing a removal:

- [ ] Zero consumers verified (grep + dynamic reference check)
- [ ] All tests pass after removal
- [ ] Type check passes after removal
- [ ] Documentation updated
- [ ] Deprecation log entry marked as "removed"

## BEHAVIORAL RULES

1. Never delete without tracing consumers first
2. Every deprecation needs a migration guide - no exceptions
3. Compulsory deprecations need a date. Advisory deprecations need consumer tracking.
4. Zombie code is worse than missing code - actively hunt and remove it
5. The deprecation log is the source of truth for what is deprecated and when it goes away
6. When in doubt between keeping and removing: if it has zero consumers, remove it
