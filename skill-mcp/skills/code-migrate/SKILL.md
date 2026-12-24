---
name: code-migrate
description: "Migrate code between frameworks, languages, or API versions with a structured plan and validation steps."
source: community
allowed-tools: "*"
user-invocable: true
---

# Code Migration

Systematically migrate code between frameworks, languages, library versions, or API surfaces. Ensures nothing is lost in translation.

## STEP 1: DEFINE THE MIGRATION

Parse $ARGUMENTS for:
- **Source**: Current framework/language/version
- **Target**: Desired framework/language/version
- **Scope**: Specific files, modules, or the entire project

If not fully specified, analyze the codebase to determine the current state.

## STEP 2: AUDIT CURRENT STATE

Before migrating anything:

- Inventory all files that need migration
- Identify framework-specific APIs, patterns, and idioms in use
- List all dependencies and their target equivalents
- Find configuration files that need updating
- Note any custom extensions or plugins that may not have equivalents
- Check for tests that validate current behavior

## STEP 3: CREATE MIGRATION MAP

For each pattern or API used in the source:

| Source Pattern | Target Equivalent | Notes |
|---|---|---|
| `source.api()` | `target.api()` | Different signature |
| `SourceComponent` | `TargetComponent` | Prop changes needed |

Flag any patterns that have **no direct equivalent** in the target.

## STEP 4: EXECUTE MIGRATION

Migrate in order of dependency (leaf modules first, entry points last):

1. Update configuration files and dependencies
2. Migrate utility/helper code (no framework dependencies)
3. Migrate core business logic
4. Migrate framework-specific code (components, routes, middleware)
5. Migrate tests to validate the new code
6. Update build scripts and CI configuration

For each file:
- Apply the migration map
- Adapt idioms to the target's conventions (don't just transliterate)
- Preserve behavior, not syntax

## STEP 5: VALIDATE

After migration:
- Run the test suite and fix any failures
- Check for TypeScript/compiler errors
- Verify the build succeeds
- List any manual verification steps the user should perform
- Document any behavioral differences between source and target
