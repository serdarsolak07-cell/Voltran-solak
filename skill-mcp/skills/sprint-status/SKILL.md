---
name: sprint-status
description: "Current sprint health: issue completion, remaining work, blockers, burndown projection. Identifies at-risk stories."
disable-model-invocation: true
user-invocable: true
allowed-tools: jira_*
model: sonnet
source: pandaos
---

# Sprint Status Report

Generate a comprehensive sprint health dashboard showing completion progress, blockers, at-risk stories, and a burndown projection for the active sprint.

## Instructions

Follow these steps IN ORDER. Do not skip steps. Do not ask the user for input -- discover everything automatically.

### Step 1: Find the Active Sprint

1. Call `jira_list_boards` to get all agile boards.
2. If there is only one board, use it. If there are multiple boards, pick the first Scrum board. If no Scrum boards exist, pick the first board of any type.
3. Call `jira_list_sprints` with the selected `boardId`.
4. Find the sprint with `state: "active"`. If no active sprint exists, report that clearly and stop.
5. Record the sprint's `id`, `name`, `startDate`, `endDate`, and `goal` (if present).

### Step 2: Get Sprint Issues

1. Call `jira_get_sprint_issues` with the active sprint's `sprintId`.
2. Collect every issue returned. For each issue, extract:
   - `key` (e.g. PROJ-42)
   - `summary`
   - `status` (the status name, e.g. "To Do", "In Progress", "In Review", "Done")
   - `issuetype` (Story, Bug, Task, Sub-task, etc.)
   - `priority`
   - `assignee` (display name, or "Unassigned")
   - `story_points` or `estimate` (if available in the issue fields)
   - `updated` (last updated timestamp)
   - `flagged` (whether the issue is flagged/impediment)

### Step 3: Status Breakdown

Categorize every issue into one of three buckets based on its status name:

| Bucket       | Matching statuses (case-insensitive)                                                |
| ------------ | ----------------------------------------------------------------------------------- |
| **Done**     | "done", "closed", "resolved", "complete", "released"                               |
| **Active**   | "in progress", "in review", "in development", "code review", "testing", "in qa"    |
| **Not Started** | everything else ("to do", "open", "new", "backlog", "selected for development") |

Compute:
- **Total issues** and **total story points** (if points are available).
- **Count and points per bucket**.
- **Completion %** = Done / Total (by count, and by points if available).
- **Active %** = Active / Total.

### Step 4: Identify Blockers

An issue is considered **blocked** if ANY of the following are true:
1. Its status name contains "block" (case-insensitive).
2. It is `flagged` / has an impediment flag.
3. It is in the "Active" bucket AND its `updated` timestamp is older than 3 calendar days from today.

For each blocked issue, call `jira_get_issue` with the issue key to get the full detail including:
- Recent comments (look for blocker context).
- Linked issues (dependencies that might explain the block).

Collect a list of blocked items with: key, summary, assignee, reason for flagging (status-blocked / flagged / stale).

### Step 5: At-Risk Stories

Calculate the sprint midpoint:
```
midpoint = startDate + (endDate - startDate) / 2
```

An issue is **at-risk** if ALL of the following are true:
1. It is in the "Not Started" bucket.
2. Today's date is PAST the sprint midpoint.
3. It has story points > 0 (or if no points are used, include all Not Started issues past midpoint).

Also flag any issue in the "Active" bucket that has been active for more than half the sprint duration with no status change -- these are likely stuck.

### Step 6: Burndown Projection

Calculate a simple linear burndown projection:

```
sprint_duration_days  = business_days(startDate, endDate)
elapsed_days          = business_days(startDate, today)
remaining_days        = sprint_duration_days - elapsed_days

done_count            = count of Done issues
velocity_per_day      = done_count / max(elapsed_days, 1)

remaining_count       = Total - done_count
days_needed           = remaining_count / max(velocity_per_day, 0.01)

on_track              = days_needed <= remaining_days
```

If story points are available, repeat the same calculation using points instead of counts.

Determine the sprint health label:
- **On Track** -- `days_needed <= remaining_days` AND no blockers
- **At Risk** -- `days_needed <= remaining_days * 1.3` OR there are blockers
- **Off Track** -- `days_needed > remaining_days * 1.3`

### Step 7: Generate the Report

Output the report using the EXACT format below. Replace all `{...}` placeholders with actual data.

---

## Sprint Health: {sprint_name}

**Sprint Goal:** {sprint_goal or "No goal set"}
**Duration:** {startDate} to {endDate} ({sprint_duration_days} business days)
**Day {elapsed_days} of {sprint_duration_days}** | **{remaining_days} days remaining**

---

### Status: {ON_TRACK | AT_RISK | OFF_TRACK}

| Metric              | Count   | Story Points |
| ------------------- | ------- | ------------ |
| Total               | {n}     | {pts}        |
| Done                | {n}     | {pts}        |
| In Progress         | {n}     | {pts}        |
| Not Started         | {n}     | {pts}        |
| **Completion**      | **{%}** | **{%}**      |

> If story points are not used in this project, omit the Story Points column entirely.

---

### Blockers ({count})

| Issue      | Summary              | Assignee    | Reason               | Days Stale |
| ---------- | -------------------- | ----------- | -------------------- | ---------- |
| {PROJ-123} | {summary}            | {assignee}  | {flagged/stale/blocked} | {n}     |

> If there are no blockers, display: "No blockers identified."

---

### At-Risk Items ({count})

| Issue      | Summary              | Assignee    | Points | Reason                      |
| ---------- | -------------------- | ----------- | ------ | --------------------------- |
| {PROJ-456} | {summary}            | {assignee}  | {pts}  | {Not started past midpoint} |

> If there are no at-risk items, display: "All items on track."

---

### Burndown Projection

- **Velocity:** {velocity_per_day} issues/day ({points_per_day} pts/day if applicable)
- **Remaining work:** {remaining_count} issues ({remaining_pts} pts if applicable)
- **Projected completion:** {days_needed} days needed, {remaining_days} days available
- **Forecast:** {Will complete on time / Will miss by ~N days / Ahead of schedule by ~N days}

---

### Team Workload

| Assignee        | Done | Active | Not Started | Total |
| --------------- | ---- | ------ | ----------- | ----- |
| {Person A}      | {n}  | {n}    | {n}         | {n}   |
| {Person B}      | {n}  | {n}    | {n}         | {n}   |
| Unassigned      | {n}  | {n}    | {n}         | {n}   |

---

### Recommendations

Based on the data above, provide 2-4 actionable recommendations. Examples:
- If there are blockers: "Prioritize unblocking {PROJ-123} -- it has been stale for {N} days and is assigned to {person}."
- If off track: "Consider descoping {N} low-priority items from the sprint to improve focus."
- If workload is uneven: "{Person} has {N} active items while {Person} has none -- consider rebalancing."
- If at-risk items exist: "{N} stories have not started and the sprint is past its midpoint. Flag these in the next standup."

Do NOT generate generic advice. Every recommendation must reference specific issue keys, people, or numbers from the data.
