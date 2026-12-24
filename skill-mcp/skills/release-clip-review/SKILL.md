---
name: release-clip-review
description: "Review release highlight clips the way a viewer sees them: render each camera stop at popup and page width, judge every frame against a fixed checklist, and report what to re-shoot or re-cut. Run after scripts/release-reel/build.mjs and before publishing. Use whenever release clips, highlight videos, or the changelog reel have been rebuilt or re-recorded."
---

# Review release highlight clips

Every framing bug in this pipeline has been invisible in the artefact being edited and obvious
in the artefact being watched. The camera track looked right as JSON. The clip looked right at
full size. And the popup showed a hard zoom into the empty middle of a panel, a search box with
its results just off the bottom edge, and a Docker clip with no Docker branding in frame.

So this review never reads the track and never watches the video. It looks at **rendered
frames, at the width they will be seen**, and nothing else.

## 1. Render the frames

```
node scripts/release-reel/review.mjs             # all clips
node scripts/release-reel/review.mjs --only docker
```

Writes `e2e/artifacts/release-review/` — one PNG per camera stop per surface, plus
`review.json` describing each: which clip, which moment, what zoom, and the width it is shown
at. Two surfaces, and they fail differently:

| Surface | Width | Fails by |
| --- | --- | --- |
| `popup` | 420px | Type too small to read; the feature cropped out of a hard zoom. |
| `page` | 820px | Zoom too soft to direct the eye; or so hard it is a face full of pixels. |

## 2. Judge every frame

Read `review.json`, then **look at every frame**. Do not sample. The bugs are per-stop, and the
one you skip is the one that shipped.

For each frame, answer:

1. **Is the subject in frame?** The `moment` says which stop this is; the clip's `stops` name
   what it was aimed at. If the frame does not contain that thing, the shot is broken — not
   "could be better".
2. **Can you read it?** Read the actual words in the frame. If UI labels are mush at this
   width, the stop needs a harder zoom or a tighter ROI.
3. **Is the feature identifiable?** An integration clip must show something that says which
   integration — the app's icon, its name in a header. A panel of generic rows is not a Docker
   clip just because it was filmed in Docker.
4. **How much of the frame is empty?** Roughly: more than half dead whitespace means the ROI is
   a container, not content. Re-measure the content inside it.
5. **Does it contradict the copy?** The highlight blurb claims something. A frame showing an
   unfiltered list under a search box actively disproves "search finds anything".
6. **Is the control that was CLICKED in frame, not just the row containing it?** A settings row
   is wider than the window at 3x and gets aligned left, so the switch on its right edge falls
   outside. A clip that shows a toggle's label and its consequence, but never the toggle, is
   showing the result of a click the viewer did not see.

Then check the MOTION, which no single frame shows:

- **Does the zoom go in and back out?** Compare the entry stop's zoom to the next stop's in
  `<clip>.camera.json`. Higher then lower is an overshoot the viewer sees on every loop.
- **Do stops in one column share an x?** A settings page read top to bottom must pan straight
  down. Any x drift between those stops is the side-to-side wobble.
- **Is there a `through: true` waypoint on a purely vertical move?** There should not be. Pulling
  back mid-scroll reads as flinching; the waypoint is only for horizontal crossings.
- **How fast is the fastest pan?** Sample the track a few times through the longest move. Past
  roughly 120 points of frame per second it reads as jumping rather than travelling.
- **How long is the tightest shot held?** Find the highest-zoom key in `<clip>.camera.json` and
  subtract its time from the next key's. More than ~3.5s on a hard push-in means it stopped being
  punctuation and became the shot — check what is cropped OUT of frame for that whole stretch,
  because that is usually the thing the shot is about.
- **Is the camera WIDE when the payoff lands?** The push-in must be fully out before whatever
  happens next, or the clip zooms in for the set-up and hides the result. Map the marks in the
  beat's `beat.json` onto clip time (through the window and `clipSpeed`) and check the pull-out key
  sits before the mark. Being mid-move counts as failing: on the steer/queue beat the camera was
  still travelling out as the steered message was consumed, so the answer changing — the whole
  point — happened behind a chip. If the gap is too short at the beat's pace, the fix is a slower
  `clipSpeed`, not a shorter dwell that nobody can read.
- **Does a configured `panelStopZoom` actually appear in the track?** Compare the number in
  `e2e/release-reel.config.json` against the `z` in the emitted keys. A zoom that was silently
  fit-limited to something lower is the failure this rule exists to catch, and it looks like the
  config being ignored — because it is.
- **Is every ROI the spec measured present in `stops`?** The build prints the stop list, and a
  stop that was collapsed into its neighbour leaves no error behind — the shot is simply absent.
  Two stops on the SAME element with a pull-out between them are the case to watch: they are a
  second visit, not a duplicate, and the steer/queue beat lost its queued-message push exactly
  this way. If a label from the spec is missing from `stops`, find out which rule ate it before
  assuming the beat did not need it.

## 3. Report

One line per finding, with the frame path, ordered worst first. Say which fix each needs, and
be precise about which half of the pipeline it lives in — they cost very different amounts:

| Fix | Where | Cost |
| --- | --- | --- |
| Zoom, timing, trim, camera framing | `scripts/release-reel/build.mjs`, `e2e/release-reel.config.json` | seconds, no re-record |
| Which element is measured (`ctx.roi`), what the app does on screen | `e2e/specs/release-clip-*.spec.ts` | a re-record, ~2 min, and beat 4 needs a live model |

Prefer the cheap half. A stop framing the wrong part of the right element is a build fix; a
stop framing the wrong element is a re-record.

If every frame passes, say so plainly and name what you checked. "Looks good" without the
checklist is not a review.

## 4. Re-review

After any fix, re-render and look again. The failure mode of this loop is fixing the frame you
were told about and shipping the three you did not re-check — so the second pass reads every
frame again, not just the changed clip.
