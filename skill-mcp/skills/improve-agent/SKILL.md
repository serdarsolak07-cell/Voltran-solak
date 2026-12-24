---
name: improve-agent
description: "Improve AI agent behavior: analyze failure cases, refine prompts, add guardrails, and optimize tool usage."
source: community
allowed-tools: "*"
user-invocable: true
---

# AI Agent Improvement

Analyze and improve an AI agent's behavior by studying failure cases, refining prompts, and adding guardrails.

## STEP 1: ASSESS CURRENT BEHAVIOR

Parse $ARGUMENTS for the agent to improve. Analyze:

- Agent's system prompt and instructions
- Available tools and their descriptions
- Known failure cases or problematic behaviors
- User feedback or complaints
- Conversation logs if available

## STEP 2: IDENTIFY FAILURE PATTERNS

Categorize common failures:

### Prompt Issues
- Ambiguous instructions leading to inconsistent behavior
- Missing edge case handling in system prompt
- Conflicting instructions
- Insufficient examples for complex tasks

### Tool Usage Issues
- Using the wrong tool for the task
- Missing tool calls (should have used a tool but didn't)
- Incorrect tool parameters
- Not handling tool errors gracefully

### Output Issues
- Inconsistent formatting
- Too verbose or too terse
- Hallucinated information
- Missing important context in responses

### Safety Issues
- Jailbreak vulnerabilities
- PII leakage
- Harmful or inappropriate responses
- Prompt injection susceptibility

## STEP 3: IMPLEMENT IMPROVEMENTS

For each failure pattern:

### Refine Prompts
- Make ambiguous instructions specific
- Add negative examples ("Do NOT...")
- Add edge case handling instructions
- Use structured sections (XML tags or markdown headers)

### Improve Tool Descriptions
- Make tool descriptions more precise
- Add examples of when to use each tool
- Clarify parameter requirements
- Add error handling instructions

### Add Guardrails
- Input validation before processing
- Output validation before responding
- Content filtering for safety
- Fallback behaviors for uncertain situations

## STEP 4: VERIFY

Test improvements against:
- Previously failing cases (should now succeed)
- Existing passing cases (should not regress)
- New edge cases surfaced during analysis
- Adversarial inputs (prompt injection, jailbreak attempts)

## STEP 5: REPORT

Document:
- Issues identified and their severity
- Changes made and rationale
- Test results (before vs. after)
- Remaining known issues and planned improvements
