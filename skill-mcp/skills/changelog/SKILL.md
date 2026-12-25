---
name: changelog
description: "Generate a user-facing changelog from git commits since the last tag. Groups by type, filters noise, and writes RELEASE_NOTES.md for a release or CHANGELOG.md for a plain run."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
allowed-tools: Bash, Read, Write
---

# Changelog Generator

Generates a clean, user-facing changelog from git history. Filters technical noise and presents changes in terms users care about.

## STEP 1: DETERMINE RANGE

Parse $ARGUMENTS for the version range. Defaults:
- `changelog` — from the last git tag to HEAD
- `changelog v1.2.0..v1.3.0` — between two specific tags
- `changelog 30d` — last 30 days

Run:
```bash
git log $(git describe --tags --abbrev=0)..HEAD --oneline --no-merges
```

If no tags exist, use the full history.

## STEP 2: CATEGORIZE COMMITS

Group commits into these categories (keep only user-relevant changes):

**New**: New features or capabilities added
**Improved**: Enhancements to existing features, performance improvements
**Fixed**: Bug fixes, error corrections
**Removed**: Features or options that were removed

**Filter out completely** (do not include in changelog):
- Dependency version bumps (`bump X from 1.2 to 1.3`)
- Internal refactors with no user-visible effect
- CI/CD configuration changes
- Typo fixes in code comments
- Test file changes

## STEP 3: WRITE USER-FACING DESCRIPTIONS

Rewrite each commit message in user-facing language:
- Commit: `refactor(auth): extract token validator into separate module`
  - Skip — no user-visible change
- Commit: `fix: session not persisting after page refresh`
  - Include as: "Fixed session not persisting after page refresh"
- Commit: `feat: add dark mode toggle to settings`
  - Include as: "Dark mode toggle added to Settings"

Use present tense for New/Improved, past tense for Fixed.

## STEP 4: FORMAT THE CHANGELOG

Section headings are `##`, never `###`, and no version or date line sits above them.

```markdown
## New
- Description of new feature

## Improved
- Description of improvement

## Fixed
- Fixed description of bug

## Removed
- Description of removed feature
```

Omit empty sections.

**The heading level is load-bearing in two places, and neither fails loudly.**

- `scripts/create-milestone-survey.mjs` finds the section with `/^##\s+New\b/i` and stops at
  the next `/^##\s+/`. Against `### New` it finds no section at all, so the release ships
  without its PostHog milestone survey and nothing reports an error.
- `parseReleaseNotes` (`api/lib/changelog-highlights-parse.ts`) splits sections on `/^##\s+/`
  as well. A `## Highlights` block followed by `### New` is never terminated, so the whole rest
  of the notes is swallowed into the highlights block and validated as highlight bullets.

**No version or date line.** `RELEASE_NOTES.md` is the body of a single release, and the version
and date already come from the tag and the GitHub release. A `## [version]` heading duplicates
both, and written with a dash it also trips the publish check below.

## STEP 5: WRITE THE NOTES

Where the output goes depends on why you were run:

- **For a release**, which is the case `release-highlights` consumes: write the sections into
  `RELEASE_NOTES.md`, replacing the previous release's body. CI reads that file into the GitHub
  release, and `/release-highlights` reads it back at its step 1.
- **For a plain `/changelog` invocation** with no release in flight: prepend the new section to
  `CHANGELOG.md` as before, or create the file if it does not exist. A `## [version], YYYY-MM-DD`
  heading still earns its place there, because that file accumulates many entries and needs them
  separated. Use a comma rather than a dash.

If both could apply, ask which. Writing a release's notes into `CHANGELOG.md` leaves
`RELEASE_NOTES.md` holding the previous release, which `release-highlights` reports as stale
notes and refuses to work from.

## HOUSE STYLE: NO EM OR EN DASHES

Never write `—` or `–` in the notes. Use a comma, a colon, or two sentences.

This one is enforced downstream, not merely preferred. `api/lib/changelog-parse.ts` rejects an em
or en dash anywhere in the notes body, and `POST /changelog/publish` returns a 400 naming the
offending line. A draft that carries one does not fail here, where fixing it is a one-character
edit. It fails at publish time, which is step 7 of `docs/RELEASING.md`, after the clips have
already been filmed, reviewed and uploaded.

Hyphens are unaffected, so `data-layer-first` and `--no-verify` are fine.

## YOU DO NOT WRITE THE `## Highlights` BLOCK

Emit `## New`, `## Improved`, `## Fixed` and `## Removed` only. Choosing which changes deserve a
highlight, and writing that block, belongs to the `release-highlights` skill: it proposes 2 to 4,
stops for a go-ahead, films one clip per highlight, and rewrites the block whenever the user
swaps a pick.

Two writers for one block is how the two drift apart. If a `## Highlights` block already exists
in `RELEASE_NOTES.md`, leave it exactly as it is and write your sections below it.

## ANTI-PATTERNS

- Including internal implementation details users don't care about
- Generic entries like "Various bug fixes and improvements"
- Including every commit without filtering
- Using developer jargon ("refactor", "DX", "CI pipeline")
- Writing in past tense for new features ("Added X") — prefer present ("X now supports Y")
