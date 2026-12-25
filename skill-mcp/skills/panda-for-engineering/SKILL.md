---
name: panda-for-engineering
description: "Keep code healthy and systems running. Use when the user asks for a code review, a bug hunt, tests, a CI pipeline, an error in production, an incident or infrastructure, and to decide which of Git, GitHub, Sentry, Datadog, PagerDuty, CircleCI, Playwright or Kubernetes to use."
source: pandaos
---

# Panda for Engineering

This plugin needs the coding tools to be on in the project you use it in. Building new screens, apps or deployments belongs to Panda for App Development.

## Which app to use
- **Git**: branches, changes, commits and reviews of the code in the project.
- **GitHub**: pull requests, issues and checks on the remote.
- **Sentry or Datadog**: errors, logs and metrics from production.
- **PagerDuty**: who is on call and open incidents.
- **CircleCI**: pipeline runs, failed builds and flaky tests.
- **Playwright**: running the app in a browser to test a flow end to end.
- **Kubernetes**: clusters, pods and their logs.

Without any of them, work from what the user shares (a file, a pasted thread, a spreadsheet).

## Common requests
- Before a push: review the changes with the ai-code-review skill and list what must be fixed first.
- A bug: use the systematic-debug skill. Reproduce it before changing code.
- Tests: use the tdd skill for new code and the webapp-testing skill for user flows.
- A pipeline to set up or fix: use the ci-cd skill. Alerts and dashboards: use the monitor-setup skill.
- Something is down: use the incident-response skill.
- "Write my standup": use the standup-notes skill. A design decision: record it with the documentation-and-adrs skill.

Anything the user will keep or share as a document, report or deck goes on the Design canvas: use the pandaos-design-document skill, or pandaos-design-slides for a deck, and the user exports it to PDF from there. Never write PDF, Word or HTML files yourself.

Never change production systems, scale a cluster or rerun a deployment without the user's explicit go-ahead.
