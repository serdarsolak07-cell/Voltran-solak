---
name: brief
description: "Load the day's operating context at session start: status.md, today's journal entry, and the assistant knowledge files. Read-only, cheap, run it before anything else."
allowed-tools: Read, Glob, Grep
user-invocable: true
source: pandaos
---

# Brief

Load context so the rest of the session is not spent re-deriving it. This skill
reads. It never writes, never asks the user for anything it could read, and never
contacts an external service.

Run it at the start of a session, and again after a long gap.

## Instructions

### Step 1: Get the real date and time

Do this first, before reading anything dated. The date in your context was stamped
when the session started and may be hours or days stale.

Get the wall clock from the system (`date` on macOS/Linux, `Get-Date` on Windows
PowerShell). Record the date, the time, and the weekday. Everything below depends
on knowing which day "today" is.

### Step 2: Read the state

In this order, skipping what does not exist:

1. `status.md` at the project root — the current state of play.
2. `journal/<today>.md` — what already happened today, if the day is underway.
3. `journal/` — the most recent one or two entries before today, for continuity
   on anything still open.
4. `.pandaos/knowledge/assistant-context.md` — who the user is, their role, team,
   working hours, and standing priorities.
5. `.pandaos/knowledge/assistant-sources.md` — the curated list of what to watch:
   chat spaces, mail scope, board columns, calendars.

If `status.md` does not exist, say so and stop. Offer to run `orchestrate`, which
creates it. Do not invent one from nothing.

### Step 3: Report

Give a short orientation, not a recital. Six lines is plenty:

- The date and weekday, stated plainly.
- What is on for today, from `Today`.
- Anything in `Waiting On` that has aged past a few days.
- Open loops that block something happening today.
- Anything in the last journal entry that was left mid-flight.

State what was missing rather than papering over it: an absent
`assistant-sources.md` means the sweep has no allow-list and will be noisy, and
the user should know that now rather than after a bad brief.

## What this skill does not do

- It does not contact mail, calendar, chat, or boards. That is `orchestrate`.
- It does not write to `status.md` or the journal. That is `orchestrate` and
  `capture`.
- It does not decide what the user should do. It reports what is already recorded.
