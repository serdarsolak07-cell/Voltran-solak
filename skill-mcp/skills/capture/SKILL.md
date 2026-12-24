---
name: capture
description: "End-of-session write-back: turn what was discussed and done into open loops, decisions, and completed items in status.md. Asks about anything ambiguous instead of guessing."
user-invocable: true
source: pandaos
---

# Capture

The outbound half of the day. Read what actually happened in this session, sort
it, ask about what is unclear, and write it where it will be found again.

`orchestrate` is the inbound half. The two share `status.md` and never write each
other's sections.

Run this at the end of a session, when the user says some version of "let's wrap
up", and before anything that would lose the context — a long break, a topic
change after substantial work, or a session that has run long.

## Rules that make this trustworthy

**Ask before guessing.** A half-finished thought recorded as a decision is worse
than not recording it, because it will be trusted later. If you cannot tell
whether something was decided or merely discussed, ask. One round of questions is
cheap; a wrong decision record is not.

**Merge, never truncate.** You are editing a file the user also edits. Read it,
integrate into it, and preserve anything you did not put there. Never rewrite it
wholesale.

**You own `Open Loops`, `Decisions`, and `Recently Done`. Nothing else.** Never
touch `Today` or `Waiting On` — those belong to `orchestrate`.

**Nothing goes out unreviewed.** If capture produces an outbound action — a
reply, a message, a card, a calendar invite — draft it, show it, and wait. Send
only on explicit approval, and only what was approved.

## Instructions

### Step 1: Get the real date and time

Before writing any dated artifact — the journal filename, a decision date, a due
date. The date in your context was stamped at session start and may be stale, and
a journal entry filed under the wrong day is close to unfindable.

Get the wall clock from the system (`date` on macOS/Linux, `Get-Date` on Windows
PowerShell).

### Step 2: Read the session back

Go over what actually happened, not what was planned. Sort it into four piles:

| Pile | Test |
| --- | --- |
| **Decided** | A choice was made and will be acted on. Someone could disagree with it later. |
| **Done** | Something concrete finished or changed state. |
| **Open** | Something needs doing, is unresolved, or is waiting on a person. |
| **Unclear** | You cannot confidently place it in one of the above. |

Be strict about **Decided**. "We should probably use Postgres" is not a decision.
"We're going with Postgres, Ana is setting it up this week" is.

### Step 3: Ask about the unclear pile

If anything landed in **Unclear**, ask now — before writing. Keep it to one round
and make the questions answerable in a word or two:

- Was this decided, or still open?
- Is this yours, or someone else's? (Team scope: this decides where it is filed.)
- Does it have a date, or is it "sometime"?
- Is this worth remembering next week, or only today?

If the user does not answer, file it as an open loop with a note that it needs
confirmation. Never promote an unanswered question into a decision.

### Step 4: Route each item

**Personal items** — anything that is the user's own to do — go to `Open Loops`
in `status.md`, and to the personal task list if one is connected and the item has
a real date.

**Team items** — anything another person owns or needs visibility on — do not
belong in a personal file where nobody else will read them. Follow the project's
team-routing rules if present: the item goes to the team board with an owner and
a date, and `status.md` keeps a pointer to it rather than a copy. In a solo
project, everything is personal and there is nothing to route.

**Decisions** go to `Decisions`, append-only, each with the date, the choice, and
one line of why. The why is the part that has value in three months; a decision
without it reads as arbitrary and gets relitigated.

**Done items** go to `Recently Done`. Older entries roll off into the journal
rather than accumulating.

### Step 5: Write the journal entry

Append to `journal/<today>.md`, creating it if needed. The journal is the history;
`status.md` is the current state and stays short enough to read in one screen.

The entry covers: what happened, what was decided and why, what changed, and what
was left open. Write it so it is useful to someone who was not in the room —
which in three months includes the user.

### Step 6: Update `status.md` and report

Integrate into the three sections you own, preserving everything else in the file.

Then report briefly: what was recorded, what was routed outward and where, what
is still open, and anything you filed as needing confirmation. If you drafted
something outbound, show it now and wait for approval before sending.

## Do not

- Record a decision that was not made.
- Send, post, or assign anything without explicit approval of the exact content.
- Rewrite sections you do not own, or drop lines the user wrote by hand.
- Write personal facts into this skill's own logic. Standing context — who the
  team is, what matters, filing preferences — belongs in
  `.pandaos/knowledge/assistant-context.md`.
