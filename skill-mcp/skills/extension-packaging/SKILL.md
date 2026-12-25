---
name: extension-packaging
description: "Package a browser extension and submit it to a store: build the production artifact, verify it by loading it, diff the permissions, write the reviewer notes and privacy disclosure, then submit per target store."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
allowed-tools: Bash, Read, Write, Edit, Grep
---

# Extension Packaging And Store Submission

Produces the archive a store will review and the answers a reviewer will ask for. The
job is not running the zip command, it is proving the artifact works outside the dev
loop and that every permission in it can be justified in one sentence.

Two properties make this irreversible in practice. Updates ship silently to every
existing install, with no user gate between a bad release and the whole base. And a
permission added in an update that triggers a new warning **disables the extension for
every existing user** until each of them notices a prompt and accepts it.

## STEP 1: BUILD THE PRODUCTION ARTIFACT

- Build with the production configuration, never the dev build. Dev builds carry
  development-only wiring, relaxed content policy, and reload plumbing; uploading one
  is a rejection and sometimes a security finding.
- Build per target browser from the one source tree. If the project maintains parallel
  hand-edited manifests, stop and say so: they have already drifted.
- If the build generates the manifest, read the generated file. That file, not the
  config that produced it, is what the store reviews.

## STEP 2: READ THE MANIFEST BEFORE ANYTHING ELSE

Read the built manifest end to end and confirm, line by line:

- Every entry point it names was actually emitted by the build. A manifest pointing at
  a file the build did not produce is a silently missing feature, not an error.
- Output paths the manifest names are stable and unhashed.
- Content-script match patterns are the narrowest that work, not a leftover all-URLs
  pattern from a spike.
- Web-accessible resources expose the fewest files, scoped to the origins that need
  them. Anything listed here is readable by any page that knows the URL.
- The version only goes up. There is no rollback and no reuse.

## STEP 3: DIFF THE PERMISSIONS AGAINST THE LAST RELEASE

This is the step whose omission costs the most.

```bash
git diff $(git describe --tags --abbrev=0)..HEAD -- '*manifest*'
```

- List every added permission and every widened host pattern.
- For each, decide whether it triggers a new install warning. If it does, the update
  disables the extension for existing users until they accept, so it needs to be a
  deliberate decision made now rather than discovered from support mail.
- Remove anything no shipped feature uses. Spike leftovers are the most common
  avoidable rejection.
- Watch for a *shrinking* warning list. A broad permission can subsume narrower
  warnings, so fewer warnings can mean more access. Check what subsumed what.

## STEP 4: VERIFY THE ARTIFACT BY LOADING IT

Tests run against the source tree; users install the package. The gap between them is
where extension releases break, and it is invisible to a green suite.

- Load the built directory unpacked in each target browser. Not the dev server: the
  built output.
- Exercise every surface the extension declares: popup, options, side panel, devtools
  panel, and each content script on a real matching page.
- Restart or terminate the background worker, then trigger an event, and confirm the
  feature still works. Lost globals and late-registered listeners surface only here.
- Install fresh with empty storage, and separately update over the previously published
  version. Both must reach a working state.
- Check the console of every context for content-policy violations and missing
  web-accessible resources. These appear only in the production build.

## STEP 5: READ THE ARCHIVE'S FILE LIST

Produce the upload archive and read what is in it. The package is distributed as a
readable zip.

- No credentials, tokens, private keys, or internal endpoints. Anything shipped here is
  public permanently and a later version does not unpublish it.
- No environment files, local config, tests, or fixtures.
- Decide deliberately whether source maps are included, and confirm they do not embed
  sources you did not mean to ship.
- Confirm nothing in the package fetches behaviour at runtime. Fetching data is fine;
  fetching code is the remote-code ban and gets extensions removed, not just rejected.

## STEP 6: WRITE THE SUBMISSION MATERIAL

Write this from the code, not from memory.

- **One justification per permission**, tied to a user-visible feature the reviewer can
  find and use. If it cannot be written honestly in one sentence, remove the permission
  instead of rewording it. Restating the permission's name is a rejection.
- **Data disclosure that matches the code's actual network calls.** A mismatch between
  the form and what the extension does is treated as misrepresentation, not a typo. The
  bar is "necessary for the stated single purpose", not merely "disclosed".
- **Reviewer notes**: test credentials, a demo target page, and one line per permission
  saying where to see it being used. A reviewer who cannot get in rejects.
- **Single purpose, stated plainly.** Bundled unrelated features read as a vehicle for
  the permissions they need.
- Confirm the listing matches the product: real screenshots of the current build, no
  described features that are not there, no keyword stuffing.

## STEP 7: SUBMIT

- Submit per store, and treat each as an independent review. An approval in one carries
  no weight in another, and the mechanics differ: one wants readable sources and build
  instructions alongside the submission, another distributes only inside a native
  application container with its own platform review and membership requirements.
- Never rebuild the signing key or publishing identity. A new identifier is a new
  listing with zero installs.
- Budget for the slowest target and treat review as an unbounded dependency. Published
  guidance is measured in days with a documented tail of weeks, so a submission is
  never a step in a release-day plan.
- Tag the commit that produced the uploaded artifact, so the shipped build is
  reproducible later.

## STEP 8: AFTER

- Confirm the published version updates an existing install cleanly, rather than
  assuming the store's success screen means users got a working extension.
- A broken release is fixed by publishing a higher version. There is no rollback.
- Treat a policy deprecation notice as scheduled work with a deadline. Policies are
  enforced retroactively and the end state is removal from the store.

## What NOT to do

- Do not upload a dev build.
- Do not submit without loading the production artifact in every target browser.
- Do not add a permission late in the release to make one feature work.
- Do not obfuscate or otherwise transform code so a reviewer cannot follow it. That is
  its own rejection category, independent of whether the code is malicious.
- Do not reuse a version number or expect to replace a published one.
