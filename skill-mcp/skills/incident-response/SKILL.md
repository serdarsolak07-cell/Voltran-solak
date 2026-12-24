---
name: incident-response
description: "Guide incident response: triage, diagnose, mitigate, communicate, and write post-mortems for production issues."
source: community
allowed-tools: "*"
user-invocable: true
---

# Incident Response

Structured workflow for handling production incidents: triage, diagnose, mitigate, communicate, and follow up.

## STEP 1: TRIAGE

Parse $ARGUMENTS for the incident details. Assess severity:

### Severity Levels
- **SEV1 (Critical)**: Service is down, data loss, security breach - all hands on deck
- **SEV2 (Major)**: Significant degradation, major feature broken - immediate response
- **SEV3 (Minor)**: Minor feature broken, workaround available - business hours response
- **SEV4 (Low)**: Cosmetic issue, no user impact - queue for next sprint

Determine:
- What is the user impact? How many users affected?
- Is data integrity at risk?
- Is the issue getting worse over time?
- What is the blast radius?

## STEP 2: DIAGNOSE

Systematic diagnosis:

1. **Gather signals**: Check monitoring dashboards, error logs, alerts
2. **Identify the change**: What changed recently? (deploys, config changes, traffic spikes)
3. **Narrow the scope**: Which service/component is failing?
4. **Find the root cause**: Trace from symptom to source

## STEP 3: MITIGATE

Take immediate action to reduce impact:

- **Rollback**: Revert the last deployment if it caused the issue
- **Scale**: Add capacity if the issue is load-related
- **Feature flag**: Disable the broken feature
- **Redirect**: Route traffic away from failing components
- **Manual fix**: Apply a targeted fix if rollback isn't possible

Priority is MITIGATION over ROOT CAUSE. Stop the bleeding first, investigate later.

## STEP 4: COMMUNICATE

Draft communications:

### Internal (Team)
- What happened (one sentence)
- Current status (mitigated/investigating/resolved)
- Who is working on it
- Next update time

### External (Users) - if applicable
- Acknowledge the issue
- Describe the impact in user terms
- Provide workarounds if available
- Commit to an update timeline

## STEP 5: POST-MORTEM

After resolution, write a blameless post-mortem:

- **Summary**: What happened, impact, duration
- **Timeline**: Chronological events from detection to resolution
- **Root cause**: Technical explanation of the failure
- **Contributing factors**: What made it worse or harder to diagnose
- **Action items**: Specific, assigned, time-bound improvements
- **Lessons learned**: What went well, what didn't, what was lucky
