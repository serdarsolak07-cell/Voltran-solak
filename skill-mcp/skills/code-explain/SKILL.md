---
name: code-explain
description: "Explain code in plain language: break down complex functions, classes, and patterns with clear annotations."
source: community
allowed-tools: "*"
user-invocable: true
---

# Code Explainer

Break down complex code into clear, understandable explanations. Works on any language, any complexity level.

## STEP 1: IDENTIFY THE TARGET

Parse $ARGUMENTS for:
- A file path, function name, class, or code block to explain
- The desired depth (overview, detailed, line-by-line)
- The audience level (beginner, intermediate, expert)

If not specified, default to detailed explanation for an intermediate audience.

## STEP 2: READ AND ANALYZE

Read the target code and identify:

- **Purpose**: What does this code accomplish? What problem does it solve?
- **Inputs and outputs**: What goes in, what comes out?
- **Dependencies**: What does it import or rely on?
- **Side effects**: Does it modify state, write files, make network calls?
- **Algorithm**: What approach or pattern does it use?

## STEP 3: EXPLAIN

Structure the explanation:

### Overview
One paragraph summary of what the code does and why it exists.

### Key Concepts
List any design patterns, algorithms, or domain concepts needed to understand the code (e.g., "This uses the Observer pattern", "This implements a trie for prefix matching").

### Walkthrough
Step through the code logically (not necessarily line-by-line):
- What happens first and why
- Decision points and branching logic
- Error handling and edge cases
- The critical path vs. fallback paths

### Connections
- How this code connects to the rest of the codebase
- What calls it and what it calls
- How data flows through it

## STEP 4: SURFACE INSIGHTS

After explaining, note:
- Any non-obvious behavior or gotchas
- Performance characteristics (time/space complexity if relevant)
- Potential improvement areas (without being asked to fix them)
- Areas where the code is particularly well-written or clever
