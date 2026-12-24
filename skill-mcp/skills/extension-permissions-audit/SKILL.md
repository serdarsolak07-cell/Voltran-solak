---
name: extension-permissions-audit
description: "Audit a browser extension's permission surface: map every declared permission to a shipped feature, move what can be optional to runtime, diff against the last release, and write the justification a store reviewer will demand."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
allowed-tools: Bash, Read, Write, Edit, Grep, Glob
---

# Extension Permission Audit

The manifest's permission list is not a technical detail. It is rendered to the user as
an install-time warning screen, quoted in the store listing, and read by reviewers as
the claim the extension has to justify. A permission added for convenience is paid for
in install conversion and review latency, every day, forever.

Run this before the first submission and again before every release.

## STEP 1: INVENTORY WHAT IS DECLARED

Read the manifest and list, separately:

- Named permissions.
- Host permissions, with the exact patterns.
- Content-script match patterns, which are a permission cost even when they look like
  build configuration.
- Web-accessible resources and the origins they are scoped to.
- Optional permissions already declared.

## STEP 2: MAP EACH ONE TO A SHIPPED FEATURE

For every entry, find the code that uses it and the user-visible feature it enables.

```bash
grep -rn "<api-namespace>\.<area>" src/
```

Three outcomes:

- **Used by a shipped feature** — keep, and write the justification now (step 5).
- **Used by nothing** — remove it. Spike leftovers that silently escalate the warning
  screen on the next release are the most common avoidable rejection.
- **Used only by code behind a flag or an unreleased feature** — remove it until the
  feature ships. Adding it later is a real cost, which is exactly why it should be
  optional from the start (step 3).

## STEP 3: NARROW WHAT REMAINS

Work down this ladder and take the first rung that works:

1. **No permission at all.** Acting on the current tab in response to the user clicking
   the extension's icon needs no scary warning; the same feature written against
   blanket host access does.
2. **Optional, requested at first use**, with the reason on screen. Consent asked in
   context is granted far more often than consent asked before the user knows what the
   extension does. Two constraints: the request generally needs a user gesture, so one
   fired from a background event or on install just fails silently, and a handful of the
   most powerful permissions must be declared up front or not at all. Check before
   designing a flow around requesting one later.
3. **Specific named origins.** A handful of hosts reads very differently to both the
   user and the reviewer than a wildcard.
4. **Broad host access** — only when a real, shipped feature demands it, and with the
   justification written.

Also confirm the extension has **one purpose**. A grab-bag needs the union of every
feature's permissions and is judged as a single overreaching product.

## STEP 4: DIFF AGAINST THE LAST RELEASE

```bash
git diff $(git describe --tags --abbrev=0)..HEAD -- '*manifest*'
```

- Flag every addition and every widened pattern.
- **A new warning-triggering permission disables the extension for every existing user
  until they accept it.** Not the feature: the whole extension. Say this explicitly in
  the audit output whenever the diff contains one.
- A *shrinking* warning list is not automatically an improvement. Broad permissions
  subsume narrower warnings, so check what subsumed what before reporting it as a win.

## STEP 5: WRITE THE JUSTIFICATIONS

One honest sentence per permission, naming the user-visible feature and where a
reviewer can see it working. Restating the permission's name is a rejected answer.

If a sentence cannot be written honestly, that is the finding: the permission is not
needed, or the feature is not designed yet.

## STEP 6: CHECK THE RUNTIME ASSUMPTIONS

Declared is not granted. Grep for code that assumes otherwise:

- Browsers let users restrict an extension to on-click or to a site list after install,
  and at least one engine treats host permissions as user-grantable by default even when
  declared. Code that assumes a declared host permission is active is a real bug there.
- Check for the permission before every use rather than caching one check's result. The
  user can revoke an optional permission at any time.
- The withheld case must degrade to a working, explained state with a re-request path,
  not a silent failure or a thrown error.
- A permission that a target browser does not implement either fails the whole manifest
  load or is ignored while the feature quietly does nothing. Verify per target.
- A granted permission is proof the user clicked once, not proof of intent. Destructive
  or data-exporting actions still need their own confirmation.

## Output

Report as a table of permission, verdict (keep / narrow / make optional / remove), the
feature it maps to, and the one-sentence justification. Then list, separately, any
release-blocking findings: new warning-triggering permissions, permissions mapped to no
code, and any place declared access is assumed rather than checked.

## What NOT to do

- Do not justify a permission by describing what the API does.
- Do not add a permission to unblock one feature without running the diff.
- Do not treat "it works on my machine" as evidence that host access is granted.
