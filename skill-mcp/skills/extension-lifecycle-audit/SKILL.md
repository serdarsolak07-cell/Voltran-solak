---
name: extension-lifecycle-audit
description: "Audit a browser extension against the browser's own lifecycle: background worker termination, top-level listener registration, lost timers and globals, surface teardown, and storage state that must survive a restart."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
allowed-tools: Bash, Read, Write, Edit, Grep, Glob
---

# Extension Lifecycle Audit

Almost every extension bug that only appears in the field is a lifetime assumption. The
background is not a running process, the popup is destroyed constantly, and content
scripts die on navigation. Code written as though any of them persists works perfectly
during development, when events arrive back to back, and fails once the user pauses for
a minute.

This audit finds those assumptions by reading the code, then forces them to fail by
hand. Both halves are required: no test framework simulates a worker shutdown for free.

## STEP 1: LISTENER REGISTRATION

Every event listener must be registered synchronously at the top level, on every
startup.

```bash
grep -rn "addListener" src/
```

For each hit, check what encloses it. A listener attached inside a promise callback,
after an `await`, inside an init function, or behind a conditional may not exist when
the browser wakes the worker to deliver the event it was meant to handle. The symptom
is an event that fires reliably while you watch and is dropped when you do not.

Install and update events fire once. If the listener is not there at startup, the event
is gone permanently for that user.

## STEP 2: GLOBALS THAT DO NOT SURVIVE

Find module-scope mutable state in the background:

```bash
grep -rn "^\(let\|var\|const\) " src/background/
```

Flag every cache, counter, queue, connection object, and `isInitialized` flag. On the
next event they are silently back at their initial values, with no error. Each one is
either derivable on demand or belongs in storage.

Also flag reads of state at module scope rather than at the start of a handler, and any
handler that does not tolerate an empty read on first run.

## STEP 3: TIMERS AND LONG WORK

- Plain deferred timers do not survive shutdown. Anything that must happen later belongs
  in the alarms API.
- Alarms have a minimum period, and it is enforced for installed extensions but not for
  unpacked ones. A too-frequent alarm therefore works on your machine and is silently
  clamped on everyone else's. Check every declared period against the documented minimum
  and against what the feature actually needs.
- A single handler that runs past the browser's limit is killed mid-flight. Long jobs
  must be chunked with progress persisted between chunks, so a restart resumes rather
  than restarts.

## STEP 4: STORAGE AS THE STATE LAYER

- Confirm the area matches the data: local for anything the extension needs to work,
  session for state a restarting worker recovers from, synced only for small user
  preferences, and never anything secret in any of them.
- Synced storage has per-item size and write-rate limits. A write that exceeds one fails,
  and code ignoring the error simply loses the data. Check every synced write handles
  failure.
- Storage is not transactional. Flag read-modify-write on an object from more than one
  context: it clobbers concurrent changes. Key by the smallest independent unit, or
  funnel contended updates through the background.
- Every read needs a default that produces a working UI rather than a blank one.
- Confirm the stored shape is versioned and that any change to it ships with a
  migration. Users update from arbitrary old versions, and a shape change without one is
  a corrupted profile.
- Surfaces should watch the change event rather than polling.

## STEP 5: SURFACE LIFETIMES

- **Popup**: destroyed on every focus loss, including clicking the page behind it. Flag
  any state held there and any async work started there and awaited, since a fetch begun
  in a popup dies with it. Long work belongs in the background with the popup reading
  progress.
- **Side panel**: persists across navigation, so flag subscriptions and observers with no
  cleanup, and any binding to the active tab made once at open rather than re-resolved
  when the tab changes.
- **Content scripts**: die on navigation and can be torn out by the page at any moment,
  constantly in a single-page app. Flag anchors to nodes assumed to survive, and confirm
  there is an observer that re-attaches.
- **Options page**: must work opened cold with nothing stored.

## STEP 6: FORCE THE FAILURES BY HAND

Read-only review does not prove any of this. Run the built extension and work the
checklist, recording the result of each:

1. Terminate the background worker, then trigger each event-driven feature. Every one
   must still work.
2. Leave the extension idle long enough for the worker to be shut down by the browser,
   then repeat.
3. Open the popup, click the page behind it to destroy it, reopen it. State must be
   restored from storage, not lost.
4. Install fresh with empty storage and use every surface.
5. Update over the previously published version and use every surface.
6. Navigate a single-page app that a content script matches, without a full reload, and
   confirm the UI re-attaches.

Keep the checklist in the repository. It is the only layer that proves the failures
unique to extensions, and it has to be re-run per release.

## Output

Report each finding as: file and line, the lifetime assumption made, what it breaks in
the field, and the fix. Separate the ones proven by step 6 from the ones found by
reading, and say plainly which checklist items were actually run.

## What NOT to do

- Do not conclude the lifecycle is fine because the unit tests pass. The tests replaced
  the lifecycle with a stub, which is exactly the thing under audit.
- Do not fix a lost global by making the worker stay alive. Persist the state instead.
- Do not report step 6 items as passing without running them.
