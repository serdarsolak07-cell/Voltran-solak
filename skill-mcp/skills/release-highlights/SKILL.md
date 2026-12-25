---
name: release-highlights
description: "Turn a curated RELEASE_NOTES.md into a public changelog entry: pick the 2 to 4 most user-relevant changes, film a short clip per highlight by driving the real app, upload them to Supabase Storage, and publish the release to share.pandaos.ai/changelog. Record pre-tag from inside the app; publish after the GitHub release is live."
user-invocable: true
disable-model-invocation: false
source: pandaos
---

# Publish a Release Highlight Reel

You turn an untagged, curated release into a live public changelog entry, with a short clip per
highlight filmed from the real app, with no manual authoring by the user. You choose the
highlights, write them, film them, and publish. The user never has to author copy or pick from a
menu, but they do give a go-ahead before you start filming: see step 2.

**Record pre-tag; publish after the GitHub release is live.** Filming needs the app built from
the branch being released, so it happens before the tag. Publishing is the public announcement,
so it happens once the release exists and is downloadable — step 7 of `docs/RELEASING.md`, not
step 1. The upsert is keyed on `version`, so this ordering costs nothing and a re-run is safe.

**Run this from a conversation, with the app running.** Publishing itself is just an
authenticated POST and would run anywhere — but CAPTURE drives the real Electron app under
Playwright, and some beats need a live model or a Docker daemon. That half is inherently
supervised, which is why the release is a conversation rather than a CI job. See
`docs/RELEASING.md` step 1.

## House rules

- **No emojis, ever** — in the reel, in the notes, in your messages. For icons, use inline
  **lucide** SVG.
- **No em dashes or en dashes in visible copy.** Colon, comma, or plain hyphen.
  This one is enforced: `api/lib/changelog-parse.ts` rejects a dash in the notes body, a
  highlight's title, blurb, prose or points, and the headline and summary, so the publish
  returns 400 naming the line. Fix the sentence rather than working around the check. Hyphens
  are fine, so `data-layer-first` and `--no-verify` pass.
- **Never edit `## New` / `## Improved` / `## Fixed`.** `scripts/create-milestone-survey.mjs`
  parses `## New` out of the published release body to create PostHog surveys. You only ever
  add or rewrite the `## Highlights` block above them.
- **A beat that will not record stops the run and asks.** Nothing in the pipeline detects an
  unfilmable beat, so whether that highlight ships a screenshot, waits for a fixed spec, or goes
  out as text is a judgement about the release, and it belongs to the user. Never substitute a
  still and never quietly drop a highlight. The rule is in step 4.

## The flow

### 1. Gather

Read, in this order:

1. `RELEASE_NOTES.md` — the curated notes for the release about to ship.
2. `package.json` `version` — the version being released. Strip nothing; the publish route
   accepts `0.3.13-beta.9` or `v0.3.13-beta.9`.
3. `git log $(git describe --tags --abbrev=0)..HEAD --oneline` — what actually landed since
   the last tag, to catch anything the notes undersell or omit.

If `RELEASE_NOTES.md` is empty or is still the previous release's notes (compare against the
last tag), stop and say so. Do not invent release notes.

**`/changelog` is the step that produces the notes this one consumes.** It reads the commits
since the last tag, drops the ones no user cares about, and groups the rest into New, Improved,
Fixed and Removed. Run it first and curate what it gives you. Writing the notes from scratch is
how the two end up as unrelated rituals, and how a release ships notes that disagree with the
log this skill is about to read back.

For a release it writes `RELEASE_NOTES.md` directly, with `## New` / `## Improved` / `## Fixed`
at the heading level everything downstream parses, and with no dashes in the copy. You should
not have to reshape what it produces. If you find yourself fixing heading levels or stripping a
version line, the notes were hand-written or came from an older run of that skill, so fix them
once here rather than working around them.

The one thing it deliberately leaves to you is the `## Highlights` block. It never writes one,
because selection is step 2 above and the block is step 3 below. If a previous run of this skill
left a block in place, `/changelog` leaves it alone and writes its sections underneath.

None of this changes when the flow runs. Recording still happens pre-tag, publishing still
happens after the GitHub release is live.

### 2. Select the highlights

**Choose them yourself, then stop for a go-ahead before you film.** Do not ask WHAT to pick.
Selection is the part of this flow you are best placed to do: you have just read the notes and
the log, and handing that back as a menu wastes the reading. State your picks with a one-line
reason each, then ask for a yes or a swap and wait for the answer.

**The go-ahead gates capture, not the whole flow.** Writing the `## Highlights` block (step 3)
is a cheap reversible edit, and doing it first means the user approves the real copy instead of
a summary of it. Recording is the expensive, supervised half: it drives the app for minutes,
burns a live model or a Docker daemon, and is the thing a wrong pick makes you redo. So step 4
does not begin until they have answered. A run left unattended films nothing.

Pick **2 to 4** items — the bound is enforced server-side in `api/lib/changelog-parse.ts`, so
1 or 5 will be rejected at publish time.

Pick for **user-visible impact**, not engineering interest:

- A capability the user could not have before beats an improvement to one they had.
- A change they will notice within a minute of opening the app beats a background one.
- A fix only counts as a highlight if it unblocked something people actively complained about.
- When two items are close, prefer the one that films: a change with a visible before and after
  becomes a clip, an invisible one becomes a static card.

Order them by that same impact — the first highlight is the one the popup opens on and the one
the OG card names.

The picks are not final at the go-ahead either. The user can still swap one at any point up to
publish, and everything downstream of a swap stays cheap: rewriting the `## Highlights` block is
an edit, and re-filming is one beat, not the whole take. That is a reason for them to answer
quickly rather than a reason to skip asking. If they swap an item, at the go-ahead or later,
take their pick without arguing and re-run from step 3.

**Two cases stop you earlier and for a different reason**, because proceeding would publish
something false rather than merely film the wrong clip. The go-ahead is not the answer to
either, and no approval makes them safe to pass:

- `RELEASE_NOTES.md` yields fewer than 2 highlight-worthy items. That is a text-only release
  (see below), not a prompt to pad the list with background work.
- The notes and `git log` disagree about what shipped — a headline feature in the log that the
  notes never mention. Say which, and ask, because one of the two is wrong and neither you nor
  the user can tell which from here.

A fix-only release with nothing worth filming is a valid outcome: publish with no
`--highlights` and skip steps 4 and 5 entirely.

The app is built for that outcome rather than merely tolerating it. `parseHighlights()`
(`whats-new/fetch-highlights.ts`) drops any highlight without a usable clip, so an unfilmed
release yields an empty carousel and the popup falls back to the full notes. The same is true
for a single highlight whose upload failed: it disappears from the carousel and survives in the
notes. Never pad the carousel with a clipless slide to avoid the empty state. A title, a blurb
and a blank rectangle reads as a broken clip, and the fallback is the better answer.

### 3. Write the `## Highlights` block

Insert directly **above** `## New` in `RELEASE_NOTES.md`, replacing an existing
`## Highlights` block if there is one.

**A title and a one-liner is not a changelog entry.** The reader arrives not knowing the
feature exists, and leaves either knowing what it does and where to find it, or not. Write
each highlight as four layers, the way the Cursor changelog does:

```markdown
## Highlights
- **Shareable chat links**: Turn any chat into a public link, in one click.
  A chat used to exist only on the machine it ran on. Now any chat can become a link that
  renders for whoever you send it to exactly as you see it, with images and designs intact.

  Paste it into Slack and it unfurls with a title and a preview, so the thread shows what it
  is before anyone opens it.
  - **Full fidelity**: Image and design previews come across, not a text transcript.
  - **Optional password**: Gate a link without making it private to you.
  - [Sharing in the docs](https://docs.pandaos.ai/sharing)
- **Execution Environment for agents**: Decide how much of your machine an agent can touch.
  ...
```

| Layer | What it is | How to write it |
| --- | --- | --- |
| Title | The feature's name | What a user would call it, not the internal name. |
| Blurb | One sentence, after the colon | The single takeaway. It is also what the reel and the OG card show, so it must stand alone. |
| Prose | Indented paragraphs under the bullet | What it does, then why it matters. Lead with the change in the user's world, not the implementation. Blank line for a second paragraph. Two paragraphs is usually right. |
| Points | Nested `- **Label**: text` bullets, at most 4 | The concrete parts, for the reader who skims the paragraphs. Each one names something they can go and do. |
| Link | A nested bullet that is only a link | Optional, https only. Where the full story lives. |

Prose and points are optional per highlight, but a release where no highlight has either is a
release the changelog page renders as a list of one-liners. Write them.

Format rules, all enforced by `api/lib/changelog-parse.ts` and rejected at publish time:

- `- **Title**: blurb` — bold title, colon, one sentence.
- Title at most 80 characters, blurb at most 280, prose at most 1200 per highlight.
- 2 to 4 top-level bullets. At most 4 points and 1 link per highlight.
- A nested bullet is either `- **Label**: text` or a single https link. Nothing else parses.

Also send a **`headline`** with the publish payload: what the release is about in at most 90
characters ("Docker, chat search, and a boundary around your agents"). It becomes the entry's
title and demotes the version number to an eyebrow, because "0.3.13" tells a reader nothing
about whether the release is for them. A `summary` of one or two sentences sits under it.

### 3b. Film each highlight — the beat grammar

This section and the ones under it are what you design and write beats against. None of them
starts a recording: capture is step 4, and it waits for the go-ahead from step 2.

A feature clip is not "a recording of the feature". It is three shots, in this order, and the
camera stops on each one:

| Role | What it frames | Why it is not optional |
| --- | --- | --- |
| `entry` | The control that opens the feature: the icon in the dock, the row in Settings, the button in the composer. | Half of "here is a new feature" is "here is where it lives". A viewer cannot use what they cannot find, and this is the one thing they cannot work out from the rest of the clip. |
| `action` | The gesture — the click, the toggle, the typing. | It connects the entry to the result. Without it the clip cuts from a button to an outcome and asks the viewer to believe they are related. |
| `result` | What changed: the panel that opened, the list that filtered, the chip that appeared. | The payoff, and the shot the clip ends on. |

In the spec that is a handful of calls:

```ts
// hovers, measures with the pointer in frame, then clicks
await ctx.entry('dock', '[data-testid="dock-tab-docker"]')
// ... the feature does its thing ...
await ctx.roi('containers', ['[data-testid="plugin-panel-header"]', '[data-testid="docker-container-list"]'], 'result')
```

**Two ordering rules, and both of them shipped broken once:**

1. **Measure AFTER the state changes, never before.** A stop recorded before the click frames
   the control in its old state, so the one shot of the action shows no action — a switch that
   never flips, a list that never filters, a radio group that never changes. Glide, wait for the
   paint, *then* `roi()`.
2. **Put the pointer in the shot.** `ctx.entry()` exists because hand-writing `roi()` then
   `glideTo()` aims the camera a second before the cursor arrives, and the frame a viewer sees
   is a menu of nine identical rows with nothing to say which one matters.

`scripts/release-reel/build.mjs` does the rest: it plans the camera from the measured regions,
gives `entry` stops a harder zoom (they are small controls), and guarantees the entry survives
the trim — widening the window, or cutting the dead middle out and splicing the two moments
together, whichever costs less. `closeBeat` warns when a beat has no `entry`.

**For an integration or app clip, the entry stop is its icon in the dock.** Always. "PandaOS
has Docker now" is only useful next to "and this is the thing you click". Same for a settings
feature (the row in the Settings sidebar) and for a composer feature (the button, filmed in its
ordinary state before it changes).

Two failures this rule exists to prevent, both of which shipped once:

- Framing a *panel* rather than what a viewer must read. The Docker containers panel is 88% of
  the frame tall and empty in the middle, so centring on it produced a hard zoom into
  whitespace. Measure the rows, or let the top-alignment handle it — and check the result at
  popup width, not page width.
- Framing two things at once that cannot both be legible. The Queue button and the queued
  message are 57% of the frame apart; one shot holding both is readable as neither. Give them a
  gap the camera can travel in (hold ~2s between them in the spec) so they become two stops.

### 3c. The camera rules — every one of these was a shipped defect

`build.mjs` enforces these from the measured ROIs, so mostly you get them for free. They are
written down because each one was found by watching a clip that had already been approved, and
because a beat can still break them through its config.

**The clicked control must be inside the frame.** Not the row it lives in, the control. A
settings ROW is wider than the window at 3x, and a too-wide region is aligned left with the
overflow sliced off the right — which on a settings row is exactly where the switch is. The
Execution Environment clip showed "Limited environment" and its description while the toggle
being clicked sat 0.6% outside the frame, so it showed the consequence of a click nobody saw.
Fix with `panelZoom`, low enough that the whole row fits (2.5 for that beat). Check the number,
do not eyeball it.

**Entry zoom must equal the working zoom unless the entry is genuinely tiny.** The default
pushes to 4.4x on a 30px icon, and if the next stop is 2.0x the camera visibly overshoots and
settles back — an in-and-out on every play. Set `panelEntryZoom` equal to `panelZoom` and the
move becomes a pan at a scale that never changes.

**Vertical moves stay parallel.** Stops in one column (a settings page read top to bottom) share
an x, and `PANEL_COLUMN_TOLERANCE` snaps near-identical ones together so the frame cannot drift
sideways while it travels down. A vertical move also never gets the wide waypoint: the content
under it is continuous, the eye tracks it, and pulling back mid-scroll reads as the shot
flinching.

**Horizontal crossings pull back, and only those.** Two stops far apart *in x* are unrelated
screen regions with nothing legible between them, so the camera goes out, across, and in
(`PANEL_FAR_TRAVEL_X`). Both ends must already be tight — inserting a "pull-back" between the
1.0x opening and the first stop is not a pull-back, it is an extra key mid-push that splits the
ease in two and reads as a stutter.

**Waypoints are crossed at speed.** They carry `through: true`, which makes the camera ease in
on approach and out on exit instead of settling at both ends. Without it the camera stops dead
halfway across the frame — a hitch exactly where the motion should be fastest.

**Watch the peak velocity, not the duration.** A long crossing at the default move time peaked
near 148 points of frame per second, which is faster than the eye follows and reads as jumping.
`PANEL_FAR_MOVE_EXTRA` buys it back.

**Zoom is interpolated geometrically.** Apparent size is multiplicative; a linear ramp changes
the picture fast early and crawls late, and composed with a linear pan it bends the focus point
into an arc. Do not "fix" this by re-linearising it.

**A hard push-in reads, then releases.** A stop is held until the next one, so a tight shot
placed before a long wait becomes the shot: the steer/queue beat sat at 3.2x on a status chip for
fourteen seconds while the answer the chip was *about* was cropped out of frame. Any stop with an
explicit `panelStopZoom` is capped at `PANEL_STOP_MAX_DWELL` (3s) and returns to the beat's own
framing — not to wide, which reads as the clip restarting.

**The dwell is set by the gap to the next thing worth seeing, not by what feels comfortable.**
Three seconds is only the default. Override it per beat with `panelStopDwell` whenever something
happens shortly after the push-in that the tight shot would hide: the camera must be in, read, and
back OUT before it. The steer/queue beat is the case — the app consumes the steered message about
2.6s after the queued one is parked, and that consumption reads as the ANSWER changing, which a
3.2x shot on a chip crops away entirely. At the default the camera was still pulling out as it
happened, so the clip pushed in for the setup and missed the payoff.

That constraint reaches past the camera. If the gap is too short for in-read-out at the beat's
pace, **slow the beat** — `clipSpeed: 1.4` on steer/queue against 1.85 to 2.6 elsewhere, because
at 2.5x that 2.6s gap was about one second of clip time and no framing choice fits inside it.
Check the arithmetic rather than eyeballing it: map the marks in `beat.json` onto clip time
through the window and the speed, and confirm the pull-out key lands before the mark.

**A released push-in may return to the same element, and the dedupe must let it.** These two
rules interact, and the interaction is easy to break. Stops that frame the same shot are normally
collapsed into one, because emitting a move to where the camera already is restarts the ease and
reads as a stutter on a static frame. But the dwell cap has already pulled the camera fully back
out, so a later stop on that same element is a second VISIT, not a duplicate.

The steer/queue beat is the case: it pushes into the message chip twice, once for the steered
message and once for the queued one, and both stops measure the same element. With a
position-only comparison the second push was deleted as a duplicate and the queued message was
never shown at all. The check therefore skips any stop whose predecessor was a deliberate push-in
(`tight`). Anyone tightening the dedupe later has to preserve that, or beats lose their second
look silently — nothing errors, the shot is simply absent.

Corollary for what the push-in must contain: frame the **comparison**, not its outcome. That beat
pushes in while the steering entry and the queued entries are listed *together*, each with its own
icon, because that single frame is the only place the two behaviours are visibly different. Waiting
for the steer to drain and pushing in afterwards shows a result with nothing to compare it against.

**An explicit `panelStopZoom` means "crop it".** Zoom is normally fitted to the region's width so
an auto-chosen shot never slices content it did not intend to. That fit must be bypassed when a
beat names a number: the queue chip is 920px wide, so fitting it capped the push at 1.98x and the
text stayed unreadable at popup size, silently ignoring a configured 3.2x. A number in the config
is the author asking for exactly that slice.

Use `panelStopZoom` when ONE moment inside a beat needs different framing from the rest — a beat
sits at the zoom its main shot needs, and a status chip or a small control inside it will not be
legible at that scale. It is keyed by ROI label, and merged stops arrive as `a+b`, so any part
matches.

### 3d. Judge the frames, never the track

Run `scripts/release-reel/review.mjs` and invoke the **`release-clip-review`** skill. It renders
every stop at 420px and 820px, which is the only artefact that tells the truth: every framing bug
in this pipeline has been invisible in the thing being edited and obvious in the thing being
watched.

Look at every frame. The one you skip is the one that ships.

### 3e. Ordering a beat that shows two behaviours

Show the thing that acts on the present before the thing that waits. The steer/queue beat films
steer first, because steering redirects the answer **on screen now**, and queueing is about what
happens **next** — which only means anything once there is a next. Filmed the other way round the
clip ends on the smaller idea and never shows the queued message running.

And hold past the payoff until the claim completes. "Enter parks it until the turn finishes" is a
claim about the future; the clip has to contain that future, or it is an assertion with a picture
next to it.

### 3f. Copy: lead with the fact

No rhetorical opener before the substance. Every `detail` on the changelog is read by someone who
already knows what a container is and wants to know what changed.

- Not: "An agent is useful precisely because it can reach your machine, which is also the reason
  it makes people nervous." Then: "Pick Host or Limited per project from Settings."
- Not: "While the AI is replying you no longer have to sit on your hands." Then: "Type while a
  reply is still streaming."

Same rule in `RELEASE_NOTES.md`, which is the file that actually gets published — the preview
page is only a fixture.

### 3g. Bump the cache-bust when clips change

Clips are static files served by name, and a re-cut clip keeps its name. `?v=N` in the page's
`clip_url` is the only thing telling a browser the bytes moved. Rebuilding without bumping it
ships the old video against the new camera track, which looks like a camera bug.

### 4. Record, assemble, review

**Do not start this step until the user has given the go-ahead from step 2.** It is the first
step that costs a take, and it is the one the confirmation exists to gate.

One command per stage, and the split is the point: capture is slow and flaky, assemble is pure
arithmetic over what capture wrote down. **Iterating on framing must never cost another take.**

```sh
# Probe first, for a beat whose selectors have never run. Films nothing, drives the
# app, and prints what every selector in the beat matches. PANDAOS_REEL_VIDEO_DIR
# must be UNSET here: the video dir alone is what switches recording on, and a
# probe that recorded would overwrite the last real take.
PANDAOS_REEL_BEAT=06-profiles PANDAOS_REEL_PROBE=1 \
  npx playwright test --config e2e/playwright.config.ts release-clip-declarative

# Record a declarative beat, one per run, each into its own directory.
PANDAOS_REEL_BEAT=06-profiles \
  PANDAOS_REEL_VIDEO_DIR=e2e/artifacts/release-clips/06-profiles \
  npx playwright test --config e2e/playwright.config.ts release-clip-declarative

# Record a hand-written beat. One beat per spec file, so a flake loses one clip
# and not the take.
PANDAOS_REEL_VIDEO_DIR=e2e/artifacts/release-clips/01-docker \
  npx playwright test --config e2e/playwright.config.ts release-clip-01-docker

# Assemble. Cuts each beat, derives its camera, writes both to api/public/clips/
node scripts/release-reel/build.mjs --clips-only

# Review. Renders every stop at 420px and 820px
node scripts/release-reel/review.mjs
```

Then invoke the **`release-clip-review`** skill on the rendered frames. Do not skip it and do not
sample: every framing bug in this pipeline has been invisible in the artefact being edited and
obvious in the artefact being watched.

Before recording anything, check the app build is current. The specs drive `out/main/index.js`,
and in a worktree `out/` may be a SYMLINK to another checkout — filming through it records a
different branch's UI. Build in the worktree first (`npm run build`, and it needs
`NODE_OPTIONS=--max-old-space-size=8192`; the default heap dies on the renderer bundle).

#### When a beat does not record, STOP and ask

A failed beat is a decision point, not an error to work around. The capture either writes an mp4
or it does not, and nothing downstream notices the gap: `upload-clips.mjs` publishes whatever is in
the clips directory, so a missing beat silently becomes a highlight with no media, or worse, a
still you chose on the user's behalf.

Retry once, and only where a retry is honest: a flake in the spec, a stale `out/` build, an app
that was not running. A beat that needs a live model, a Docker daemon, or hardware this machine
does not have will not pass on the second run either, and re-running it is a way of not asking.

Then stop and put it to the user, naming the beat, what it needed, and what failed:

> `clip-05-azure` did not record: the beat needs a live model and the request timed out. How do you
> want to handle this highlight?
>
> 1. **Ship a screenshot.** It renders as a plain image, no camera and no controls, in both the
>    popup and on the page. Send me one or tell me where to grab it.
> 2. **Fix and re-shoot.** Tell me what to change, or set the beat up and I will run it again.
> 3. **Drop it to text.** The highlight keeps its copy on the changelog page and leaves the popup
>    carousel, and the reel is one item shorter. Below two highlights the entry publishes text-only.

Wait for the answer. Do not pick for them, do not pick the cheapest option because the release is
in a hurry, and do not carry on with the remaining beats as if the question were rhetorical: the
other beats can finish first, but the run does not reach upload with this unanswered.

#### A new feature is a JSON entry, not a new spec

Most beats need no TypeScript. Add an entry to `e2e/release-beats.json` with a `dir`, a
`$comment` saying what the beat is for, and a flat list of steps in the entry/action/result
grammar from 3b, then a matching entry by `dir` in `e2e/release-reel.config.json` for the title,
blurb and camera. `release-clip-declarative.spec.ts` runs whichever beat `PANDAOS_REEL_BEAT`
names. It refuses before recording a beat with no `entry` step or no `result` roi, so those two
mistakes cost nothing.

**Probe the selectors before you spend a take.** A beat's selectors are the part that rots, and a
real run answers one question per minute: it stops at the first miss and the timeout names only
the selector you just wrote. `PANDAOS_REEL_PROBE=1` walks the whole beat without filming, caps
every wait at three seconds, and prints what each selector matched, continuing past the misses.
One probe run tells you about every step.

A hand-written `e2e/specs/release-clip-NN-<feature>.spec.ts` is still right when the beat needs
real setup or app-specific logic: seeding Docker containers over the plugin IPC, collapsing a list
before filming it, timing a dance against a live model. Those stay in TypeScript deliberately,
because the alternative is inventing a programming language in JSON. Copy the closest existing
beat and change what it drives. Beats that need a live model or a Docker daemon say so at the top
of their file.

**A beat that opens a second window cannot be filmed.** Playwright records each window into its
own file, so the payoff lands in a recording this beat does not name and the beat's own footage
ends on the thing leaving, which reads as closing it. `closeBeat` warns and `build.mjs` refuses
the take. Re-cut the beat so its payoff stays in one window, or ship that highlight as a still.

### 5. Upload the clips

```sh
node scripts/release-reel/upload-clips.mjs --version 0.3.14 --dry-run   # check the pairs
node scripts/release-reel/upload-clips.mjs --version 0.3.14             # upload + write the payload
```

**`--version` is required, and it is the version being RELEASED, not the one in
`package.json`.** Filming is step 1 of `docs/RELEASING.md` and the version bump is step 2, so
package.json still holds the previous version here; for a stable release it never holds the right
one, because that bump reaches `main` through the promotion PR. Objects are stored under
`v<version>/`, so a wrong value uploads to a prefix nobody reads and the publish then finds no
clips for the release.

Uploads the mp4, its camera sidecar, and its poster frame to the `release-clips` bucket under
`v<version>/`, and writes `e2e/artifacts/release-reel/publish-highlights.json` pairing each
clip's URL with the exact camera track and poster that sat beside it.

**That URL is on the changelog host, not the storage origin.** It is
`/clips/v<version>/<file>`, served from the same bucket by a proxy route, because the popup
accepts media only from the host that served the entry and drops a storage URL silently.

**A `WARNING no <clip>.poster.jpg` line means that clip will open on black.** `<video>` paints
its own background until a frame decodes, so a clip with no poster is a black rectangle while it
loads and stays one if it never loads. `build.mjs --clips-only` writes a poster for every clip,
so the warning means the directory predates that: rebuild rather than publishing through it.

Needs `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` in the environment. The service-role key is
required because the bucket has no insert policy by design, and it is the narrowest credential
that can do this: it cannot run migrations and cannot reach another project.

**Never hand-assemble the highlights payload.** `clip_camera` ships INSIDE the published row, not
fetched from storage, so a row carrying a track from a previous cut fires its push-ins at the
wrong moments and reads as a camera bug rather than a stale paste. The upload step is the only
place that knows which track sat beside which mp4; let it write the pairing.

### 6. Publish

```sh
node scripts/release-reel/publish-release.mjs \
  --version 0.3.13 \
  --notes RELEASE_NOTES.md \
  --release e2e/artifacts/release-reel/release-0.3.13.json \
  --highlights e2e/artifacts/release-reel/publish-highlights.json \
  --dry-run
```

Re-run without `--dry-run` once the summary reads right.

**Auth comes from the running app, and there is no token to fetch or store.** The publish route
is admin-gated on a Supabase JWT, and those expire in about an hour, so a stored one is stale
before the next release. The script instead posts to the app's bridge, which attaches the
signed-in user's token and forwards it: the token never leaves the main process. Requirements
are that a DEV BUILD of PandaOS is running (`npm run dev`), signed in as an account with
`user_permissions.is_admin`, and in Developer Mode (the same condition capture already needs,
since that is what publishes the bridge token file).

**The installed app cannot publish, whatever its Developer Mode setting says.**
`isDevBridgeEnabled()` (`src/main/bridge-server/bridge-e2e-token-publish.ts`) returns false for
every packaged build, because `devMode` is a setting a paired phone can flip remotely and the
token file hands out a real credential. So turning Developer Mode on in `/Applications/PandaOS.app`
changes nothing, and the script keeps answering "Could not find the running app". Start the dev
build instead. The only way to publish from a packaged build is to launch it with `PANDAOS_E2E=1`
in its environment, which means quitting and restarting the app the user is working in, so prefer
the dev build.

**The script finds the dev build's port itself.** The app writes its port beside the token in
`~/.pandaos-dev/bridge-e2e.token`, and the script posts there, so nothing has to be passed. The
`target` line of the summary shows the address a run will use. `PANDAOS_BRIDGE_PORT` overrides it,
which is only needed to aim at a different running instance, such as a worktree's.

**The app must be REALLY signed in, not on the dev fallback identity.** `auth-manager.ts` signs
a dev build in as `dev@pandaos.local` with a placeholder `dev-token` whenever no real session is
stored, and `getValidToken()` hands that placeholder over happily. Supabase rejects it, so the
publish returns `401 {"error":"unauthorized"}` from the route while the app insists it is
authenticated. Check with `GET /api/auth/status` on the bridge: `provider: "dev"` means sign in
for real (dev builds use a localhost OAuth callback).

`--direct` bypasses the app and uses `PANDAOS_ADMIN_TOKEN` instead. It exists for publishing
from somewhere without the app; do not reach for it just because a run failed.

Notes:

- **`--notes` must be the notes for THAT version.** After a release ships, `RELEASE_NOTES.md`
  moves on to the next one — recover an older release's notes from its tag
  (`git show v0.3.13:RELEASE_NOTES.md`) rather than publishing whatever is on disk now.
- **Omit `--highlights` to publish text-only.** A release with no clips is a first-class entry,
  not a degraded one; most releases will never be filmed.
- The route is admin-only. A 403 means the signed-in account is not an admin, not that anything
  is misconfigured: ask an admin to run this step, or to grant the account
  `user_permissions.is_admin`.
- The upsert is keyed on `version`, so re-running replaces the entry rather than erroring. A
  retry after a bad take is safe.

### 7. Report back

- The public URL: `https://share.pandaos.ai/changelog/v<version>`.
- Which highlights carry clips and which are text-only.
- Where they are in `docs/RELEASING.md`: clips are recorded and uploaded, and the entry is NOT
  published yet. They still need to bump the version, push the tag, wait for CI, publish the
  GitHub release, and only then run the publish step (step 7).
- If they ran this after the release was already published, say the entry is live now and give
  them the URL.

## When things fail

| Symptom | Cause | Do this |
| --- | --- | --- |
| Upload refuses: "no camera track" | An mp4 without its sidecar | Re-run `build.mjs --clips-only`, which writes both in one step |
| Upload refuses: track names a different clip | A sidecar left over from an earlier build | Same — rebuild rather than hand-editing the json |
| Publish refuses: clip not in the upload payload | A beat was cut, or the upload never ran | Run the upload, or drop that highlight's `clip` field |
| Publish says "Could not find the running app" with PandaOS open | Only the installed app is running, and a packaged build never publishes the bridge token | Start the dev build with `npm run dev` and Developer Mode on (step 6) |
| Publish says "Could not reach http://127.0.0.1:<port>" | The dev build that wrote the token file has quit | Start it again with `npm run dev`, then re-run |
| Publish returns 403 | The token is not an admin | Ask for an admin token; do not retry the same one |
| Publish returns 400 about highlights | Wrong count (needs 2 to 4) or bullet shape | Fix and re-parse |
| Clip plays but the zoom is wrong | Row published with a stale `clip_camera` | Re-run upload then publish; never paste a track by hand |
| Clip plays flat and un-zoomed | The row has no `clip_camera` | Check the upload payload actually carried keys |
| A beat cannot be filmed at all | It needs a live model, a Docker daemon, or hardware this machine lacks | STOP and ask the user: screenshot, re-shoot, or text-only. Never decide it yourself (step 4) |
| Publish refuses: camera track on a screenshot | A `.camera.json` was left beside the still, or a track was pasted in | Delete the sidecar; a still has nothing to move over |
| Screenshot renders as a click-to-play box | The file is not `.png` / `.jpg` / `.jpeg` | Rename it; anything else falls through to the shared-design path |

## When a highlight cannot be filmed

Some beats will not record on the capture machine: they need a live model, a Docker daemon, or
hardware it does not have. That highlight can ship a **screenshot** rather than losing its media.

**This is the user's answer to the question in step 4, never your own conclusion.** What follows is
how to carry it out once they have chosen it.

Drop a `.png` or `.jpg` into the clips directory, named after the highlight exactly as a clip would
be (`clip-05-azure.png`), and run the upload as usual. It is picked up alongside the clips, uploaded
under the same `v<version>/` prefix, and published in the same `clip_url` field.

* **No camera track, and no poster.** A track is measured from a recording and a poster is the
  frame shown until a video decodes; neither exists here. The publish route REFUSES both on a
  still rather than accepting and ignoring them, so delete any `.camera.json` left beside it.
* **It renders flat in both places**: a plain image on the changelog page, with fullscreen but no
  play or scrub controls, and a plain image on its carousel step in the popup.
* **One or the other, never both.** A `name.mp4` and a `name.png` in the same directory is refused
  rather than silently preferring one.
* **`name.poster.jpg` is not a screenshot.** It belongs to the mp4 of the same name and is skipped,
  so a clip is never also published as a still of its own first frame.

Prefer filming. A still is the fallback for a beat that cannot be recorded, not a shortcut around a
beat that is awkward to record, and a release of four screenshots is a release that should have been
text-only.
