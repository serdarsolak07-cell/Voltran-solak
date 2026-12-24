---
name: deps-upgrade
description: "Upgrade project dependencies: identify outdated packages, plan upgrade order, handle breaking changes."
source: community
allowed-tools: "*"
user-invocable: true
---

# Dependency Upgrade

Systematically upgrade project dependencies with minimal risk of breakage.

## STEP 1: AUDIT CURRENT STATE

Parse $ARGUMENTS for specific packages to upgrade, or audit all dependencies:

- List all dependencies with current vs. latest versions
- Identify major version upgrades (potential breaking changes)
- Check for deprecated packages
- Identify packages with known vulnerabilities
- Note peer dependency requirements

## STEP 2: PLAN UPGRADE ORDER

Order upgrades to minimize risk:

1. **Patch updates** (x.y.Z): Apply all at once, very low risk
2. **Minor updates** (x.Y.z): Apply in batches, check changelogs for surprises
3. **Major updates** (X.y.z): One at a time, review migration guides
4. **Framework upgrades**: Last, after all dependencies are compatible

### Dependency Graph
- Upgrade leaf dependencies first (no other deps depend on them)
- Then upgrade intermediate dependencies
- Finally upgrade framework/core dependencies
- Respect peer dependency constraints

## STEP 3: FOR EACH MAJOR UPGRADE

Before upgrading:
- Read the changelog and migration guide
- Identify breaking changes that affect the project
- Search the codebase for deprecated API usage
- Check if the upgrade requires other dependency changes

During upgrade:
- Update the package version
- Apply migration steps from the changelog
- Update code to use new APIs
- Fix TypeScript/linting errors

After upgrade:
- Run the full test suite
- Build the project
- Manually verify critical functionality

## STEP 4: HANDLE BREAKING CHANGES

For each breaking change:
- Find all usages of the deprecated/changed API
- Apply the recommended migration
- If no migration path exists, evaluate alternatives
- Document any behavioral changes

## STEP 5: VERIFY

After all upgrades:
- Run the full test suite
- Verify the build succeeds
- Check bundle size hasn't increased dramatically
- Run the application and verify key flows
- Check for new deprecation warnings

## STEP 6: REPORT

Summary of changes:
- Packages upgraded (from version -> to version)
- Breaking changes encountered and how they were handled
- Packages skipped and why (incompatible, major effort needed)
- New deprecation warnings to address in the future
