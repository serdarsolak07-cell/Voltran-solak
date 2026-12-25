---
name: slo-implement
description: "Define and implement SLOs: set objectives, create error budgets, configure alerting, and build SLO dashboards."
source: community
allowed-tools: "*"
user-invocable: true
---

# SLO Implementation

Define Service Level Objectives (SLOs), implement error budgets, and configure alerting based on SLO burn rates.

## STEP 1: IDENTIFY SLIs

Parse $ARGUMENTS for the service. Identify Service Level Indicators (SLIs):

- **Availability**: Proportion of successful requests (non-5xx / total)
- **Latency**: Proportion of requests faster than threshold (e.g., p99 < 200ms)
- **Correctness**: Proportion of requests returning correct results
- **Throughput**: Minimum acceptable request rate
- **Freshness**: Data staleness for async systems

Choose SLIs that reflect actual user experience, not internal metrics.

## STEP 2: SET SLO TARGETS

For each SLI, define the objective:

| SLI | Target | Window | Error Budget |
|---|---|---|---|
| Availability | 99.9% | 30 days | 43.2 minutes downtime |
| Latency (p99) | 99% < 200ms | 30 days | 1% of requests can be slow |

Rules:
- Start conservative (lower targets) and tighten over time
- Consider dependencies' SLOs (you can't be more reliable than your least reliable dependency)
- Align with business requirements and user expectations

## STEP 3: IMPLEMENT MEASUREMENT

Set up SLI measurement:

- Define metric queries that calculate each SLI
- Choose the measurement window (rolling 30 days is standard)
- Implement error budget tracking (budget = 1 - SLO target, consumed by bad events)
- Ensure measurements are accurate and not biased by infrastructure issues

## STEP 4: CONFIGURE ALERTS

Set up multi-window, multi-burn-rate alerts:

### Critical (Page)
- 14.4x burn rate over 1 hour (budget exhausted in ~2 days)
- 6x burn rate over 6 hours (budget exhausted in ~5 days)

### Warning (Ticket)
- 3x burn rate over 1 day (budget exhausted in ~10 days)
- 1x burn rate over 3 days (on track to exhaust budget)

## STEP 5: CREATE DASHBOARD

Build an SLO dashboard showing:
- Current SLI values vs. targets
- Error budget remaining (absolute and percentage)
- Error budget burn rate trend
- Time until budget exhaustion at current rate
- Historical SLO compliance

## STEP 6: DOCUMENT

Write an SLO document covering:
- SLI definitions and measurement methodology
- SLO targets and rationale
- Error budget policy (what happens when budget is exhausted)
- Escalation and remediation procedures
