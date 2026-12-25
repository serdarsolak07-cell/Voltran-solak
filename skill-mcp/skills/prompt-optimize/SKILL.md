---
name: prompt-optimize
description: "Optimize LLM prompts: reduce tokens, improve output quality, add structure, and fix common prompt issues."
source: community
allowed-tools: "*"
user-invocable: true
---

# Prompt Optimizer

Analyze and optimize prompts for LLM-based features. Reduces tokens, improves output quality, and fixes common issues.

## STEP 1: ANALYZE CURRENT PROMPT

Parse $ARGUMENTS for the prompt to optimize. If a file path is given, read the prompt from the file. Analyze:

- **Length**: How many tokens? Is there redundancy?
- **Structure**: Is the prompt well-organized with clear sections?
- **Instructions**: Are instructions specific and actionable, or vague?
- **Examples**: Are few-shot examples provided? Are they good examples?
- **Output format**: Is the expected output format clearly specified?
- **Edge cases**: Does the prompt handle unusual inputs?

## STEP 2: IDENTIFY ISSUES

Common prompt problems:

- **Vague instructions**: "Do a good job" vs. "Extract the company name, founding year, and revenue"
- **Missing constraints**: No output length guidance, no format specification
- **Conflicting instructions**: Two parts of the prompt disagree
- **Unnecessary context**: Background information that doesn't improve output
- **Missing examples**: Complex tasks without demonstrations
- **Prompt injection vulnerability**: User input not properly delimited

## STEP 3: OPTIMIZE

Apply improvements:

### Reduce Tokens
- Remove redundant instructions (saying the same thing twice differently)
- Compress background context to only what affects output
- Replace verbose explanations with concise directives
- Use structured formats (XML tags, markdown headers) for clarity with fewer words

### Improve Quality
- Add specific output format instructions
- Include 1-2 high-quality few-shot examples for complex tasks
- Add negative examples ("Do NOT include..." / "Never respond with...")
- Specify handling for edge cases and ambiguous inputs
- Use delimiters to separate user input from instructions

### Add Structure
- System prompt vs. user prompt separation
- Clear sections with headers or XML tags
- Input/output schemas if applicable
- Chain-of-thought instructions for reasoning tasks

## STEP 4: COMPARE

Present the original and optimized prompts side by side with:
- Token count comparison
- List of specific changes and their rationale
- Expected quality improvements
