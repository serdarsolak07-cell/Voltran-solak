---
name: docker-diagnostics
description: "Diagnose Docker containers and explain logs: read inspect + logs + events + healthcheck to find why a container exited / OOMed / is unhealthy / crash-looping, map errors to project code, and propose a concrete fix. Also covers natural-language container ops and resource/right-sizing advice."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
---

# Docker Diagnostics

Methodology for AI-native Docker container ops in PandaOS. The `docker_*` tools (pandactions) talk to the local engine; you also have the project on disk (`cwd` = project root) with Read/Grep/Bash for mapping errors to code.

## Diagnose "why did it exit / fail?"

Gather evidence before concluding. Call these read tools (all `auto`, no confirmation):
1. `docker_inspect_container`: the decisive fields: `State.ExitCode`, `State.OOMKilled`, `State.Health` (Status + last log), `RestartCount`, `State.FinishedAt`, `State.Error`.
2. `docker_container_logs`: tail the end; the real error is usually the last 10-30 lines, not the first.
3. `docker_recent_events`: look for `die`, `oom`, `health_status: unhealthy`, repeated `restart` for this container.

Then map exit codes to causes (don't guess from the code alone, confirm with logs/inspect):
- **137** = SIGKILL. `OOMKilled: true` → out-of-memory; otherwise a manual/oomless kill or failed liveness.
- **139** = SIGSEGV (native crash). **143** = SIGTERM (graceful stop). **1/2** = app error, read the logs.
- **126/127** = entrypoint not executable / not found. **frequent restarts** = crash-loop, find the first failing boot in the logs.

Answer in three short parts: **Root cause** (1-2 sentences) → **Where** (if a stack trace/file appears, Read/Grep the project and cite `file:line`) → **Fix** (a concrete command or Dockerfile/compose/env diff).

## Explain a log line / stack trace

Read the surrounding lines for context, explain the error in plain English, then locate the referenced file/symbol in the project (Grep) and cite `file:line` with the fix. Prefer the offending app code over the framework frames.

## Natural-language ops

For requests like "restart the failing api" or "tail the db logs til it's ready":
1. Resolve the fuzzy target with `docker_list_containers` (match by name/compose service/state). If ambiguous, ask.
2. **State the resolved container name** before any mutating call, lifecycle tools (`docker_restart`/`stop`/`kill`/`remove`/`compose_*`/`exec`) are `confirm`-gated, so the user approves; make the target unambiguous in your message.
3. For "til it's ready", poll logs/health and report when the readiness line / `healthy` appears.

## Resource advice

Use `docker_system_df` (reclaimable bytes) and `docker_container_stats` (mem usage vs limit). Explain what's reclaimable and why it's safe, and right-size limits: if a container sits near its mem limit and OOMs, recommend a specific higher limit (or a Node `--max-old-space-size` cap). Reclaim via `docker_system_prune` (confirm-gated), say what will be deleted first.

## Output rules

- Lead with the answer; keep tool narration out of the reply.
- Propose fixes as copy-pasteable commands or unified diffs.
- Never print secrets from env/inspect; redact tokens/passwords.

## Cross-tool linking (container ↔ PR / CI / project)

To map a container to its source: read its labels (`docker_inspect_container`), `org.opencontainers.image.source` (repo), `.revision` (commit sha), and `com.docker.compose.project.working_dir` (host project path). Then:
1. Match the revision against the current project (`git log`/`git branch --contains` in cwd) to find the branch.
2. Find the PR for that branch (`github_list_prs`) and its CI/deploy state (`github` / `vercel` tools).
3. Report repo · branch · PR (number + state) · CI status, and whether the running image is **stale** vs the branch head (compare shas).
If the image carries no labels, say so and fall back to matching the compose working_dir against the open project.
