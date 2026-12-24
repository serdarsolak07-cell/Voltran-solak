---
name: multi-agent-optimize
description: "Optimize multi-agent systems: reduce latency, improve coordination, minimize token usage, and fix bottlenecks."
source: community
allowed-tools: "*"
user-invocable: true
---

# Multi-Agent Optimization

Analyze and optimize multi-agent systems for performance, cost, and reliability.

## STEP 1: MAP THE SYSTEM

Parse $ARGUMENTS for the multi-agent system to optimize. Analyze:

- **Agent inventory**: List all agents, their roles, and capabilities
- **Communication patterns**: How agents pass messages (direct, broadcast, queue, shared state)
- **Orchestration**: How agents are coordinated (sequential, parallel, hierarchical, swarm)
- **Tool usage**: What tools each agent has access to and how they're shared

## STEP 2: IDENTIFY BOTTLENECKS

Analyze the system for:

- **Latency**: Which agent calls are sequential when they could be parallel?
- **Token waste**: Are agents receiving context they don't need? Are system prompts bloated?
- **Redundant work**: Are multiple agents doing the same analysis?
- **Coordination overhead**: Is inter-agent communication adding unnecessary round trips?
- **Error cascading**: Does one agent's failure bring down the whole system?

## STEP 3: OPTIMIZE

Apply optimizations:

### Reduce Latency
- Parallelize independent agent calls
- Use streaming for long-running agents
- Cache frequently-requested agent outputs
- Reduce prompt sizes to decrease time-to-first-token

### Reduce Cost
- Use smaller models for simpler agents (routing, classification, extraction)
- Minimize context window usage with targeted prompts
- Deduplicate shared context across agents
- Add early termination conditions

### Improve Reliability
- Add retry logic with exponential backoff per agent
- Implement circuit breakers for failing agents
- Add fallback agents or simplified paths
- Validate agent outputs before passing to next stage

## STEP 4: VERIFY

After optimization:
- Compare before/after latency and token usage
- Verify output quality hasn't degraded
- Test failure scenarios to confirm resilience
