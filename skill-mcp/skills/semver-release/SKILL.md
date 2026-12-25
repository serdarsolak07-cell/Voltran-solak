---
name: semver-release
description: "Cut a library release: classify the change against the declared public API, pick the version, update the changelog, and verify the package contents before publishing."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
allowed-tools: Bash, Read, Write, Edit, Grep
---

# Library Release

Releases a package to a registry. The job is not running the publish command, it is
deciding what the version number is allowed to be and proving the artifact is correct
before it becomes permanent.

Registry publishes are effectively irreversible. Most registries let you deprecate or
yank a version but not replace one, and consumers who already installed it keep what
they got. Everything here exists because the fix after the fact is worse than the check.

## STEP 1: ESTABLISH THE PUBLIC API

Find the declared entry points before looking at any diff. Only what is reachable
through them counts as public.

- Read the manifest's exports or entry-point declaration.
- If the project declares its public surface in a rules file, that declaration wins over
  what happens to be technically importable.
- If nothing is declared, say so and stop. A release cannot be classified against an
  undefined surface, and guessing here is how a patch release breaks consumers.

## STEP 2: CLASSIFY THE CHANGE

Diff since the last release tag:

```bash
git log $(git describe --tags --abbrev=0)..HEAD --oneline --no-merges
git diff $(git describe --tags --abbrev=0)..HEAD --stat
```

Classify against the public surface only:

- **Major** — anything an existing consumer must change code to absorb: a removed or
  renamed export, a narrowed parameter type, a widened return type, a new required
  argument, changed default behaviour, a dropped runtime or platform, a raised minimum
  language version.
- **Minor** — new capability that existing code can ignore: a new export, a new optional
  argument, a new accepted input.
- **Patch** — behaviour that already matched the documentation and now matches it more
  closely. Bug fixes, performance, internal refactors.

Two traps worth checking explicitly:

- A bug fix is **major** when consumers demonstrably rely on the buggy behaviour. The
  question is not whether the old behaviour was correct, it is whether code depending on
  it will now break.
- Changing anything reachable but undocumented is still breaking if people reached it.
  Undocumented is not the same as unused.

If the classification is genuinely ambiguous, choose the higher one and say why. A
needless major costs an upgrade note; a missed one costs trust.

## STEP 3: PRE-1.0 AND PRERELEASE

- Below `1.0.0` the guarantee is weaker but not absent. Breaking changes go in the minor
  position. Do not treat pre-1.0 as licence to break silently.
- Use a prerelease suffix for anything not ready to be a default install, and confirm the
  publish is tagged so it does not become the version a bare install resolves to. This is
  the single most common accidental-breakage path in a release.

## STEP 4: CHANGELOG

Use the `changelog` skill for generation, then edit for consumers rather than committers.

- Lead with breaking changes and give each a migration line: what to change, not just
  what changed.
- Name every deprecation and the version it will be removed in.
- Omit internal refactors, CI, and dependency bumps that do not affect the installed
  artifact.

## STEP 5: VERIFY THE ARTIFACT BEFORE PUBLISHING

This step catches the failures tests cannot, because tests run against the source tree
and consumers install a packed archive.

- Produce the package archive and **read its file list**. Confirm the build output is
  present, and that source maps, tests, fixtures, environment files, and local config are
  not. A published archive is public forever.
- Install the packed archive into a scratch project outside the repo and import it the
  way a consumer would. A green test suite alongside a broken packaging config is the
  normal failure, not the rare one.
- Confirm the declared entry points resolve for every module format the package claims to
  support. Claiming a format you do not ship is a broken install for whoever uses it.
- Confirm the type declarations resolve if the package ships types.

## STEP 6: PUBLISH

- Prefer the registry's trusted-publishing or OIDC flow from CI over a long-lived token
  on a laptop. Where it is available it also attaches provenance without extra work.
- Tag the commit with the version and push the tag. The tag and the published version must
  refer to the same tree, or nobody can reproduce the release later.
- Never reuse a version number. If something is wrong, publish a higher one.

## STEP 7: AFTER

- Verify the published version installs from the registry in a clean directory. Do not
  assume the publish succeeded because the command exited zero.
- If the release is bad, publish a fixed higher version first, then deprecate the bad one.
  Deprecating or yanking first leaves consumers with no working version to move to.

## What NOT to do

- Do not bump the version and publish in one unreviewed step.
- Do not classify from commit messages alone. Commit messages describe intent; the diff
  describes what shipped.
- Do not publish from a dirty working tree.
- Do not add a registry token to the repository under any name.
