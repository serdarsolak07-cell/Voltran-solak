---
name: internal-comms
description: "Draft internal communications: team updates, announcements, decision summaries, and status reports from project context."
source: anthropic
allowed-tools: "*"
user-invocable: true
---

# Internal Communications Drafter

Draft clear, concise internal communications based on project context, code changes, or team updates.

## STEP 1: DETERMINE COMMUNICATION TYPE

Parse $ARGUMENTS for the type of communication needed:

- **Team update**: What happened this week/sprint, what's next
- **Announcement**: New feature, breaking change, deprecation, process change
- **Decision summary**: Document a technical or product decision with rationale
- **Status report**: Project health, blockers, progress against milestones
- **Incident report**: What happened, impact, root cause, remediation

If not specified, infer from context.

## STEP 2: GATHER CONTEXT

Collect relevant information from the project:

- Recent git commits and their messages
- Open PRs and their descriptions
- Changed files and their nature (features, fixes, refactors)
- README or changelog entries
- Any context provided in $ARGUMENTS

## STEP 3: DRAFT THE COMMUNICATION

Write the communication following these principles:

### Structure
- **Lead with the headline**: What is the one thing the reader needs to know?
- **Context**: Why does this matter? What prompted it?
- **Details**: Specifics, but only what the audience needs
- **Action items**: What does the reader need to do, if anything?
- **Timeline**: When is this happening / when does it take effect?

### Tone
- Professional but not stiff
- Direct and specific, no filler
- Appropriate urgency (don't alarm for routine updates, don't undersell breaking changes)
- Technical depth matched to the audience

### Length
- Team updates: 3-5 bullet points with brief context
- Announcements: 2-3 paragraphs max
- Decision summaries: Problem, options considered, decision, rationale
- Status reports: Dashboard-style with red/yellow/green indicators
- Incident reports: Timeline, impact, root cause, action items

## STEP 4: REVIEW AND REFINE

Before presenting the draft:

- Remove jargon that the target audience won't understand
- Ensure all claims are backed by evidence from the codebase
- Check that action items are clear and assigned
- Verify dates and version numbers are accurate
- Trim anything that doesn't serve the reader
