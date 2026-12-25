---
name: doc-coauthor
description: "Co-author technical documentation: read existing docs, identify gaps, write missing sections, improve clarity and structure."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: anthropic
allowed-tools: Read, Write, Glob, Grep, Bash
---

# Documentation Co-Author

Reads existing documentation, identifies gaps, and produces clear, accurate technical content that fits the project's documentation style.

## STEP 1: UNDERSTAND THE SCOPE

Parse $ARGUMENTS for:
- The feature, API, or system to document
- The target audience (end users, developers, contributors)
- The documentation format (README, API reference, tutorial, how-to guide)

If not specified, read the project's existing docs to determine scope.

## STEP 2: AUDIT EXISTING DOCUMENTATION

Read all existing documentation files for the target:
- What is already documented?
- What is outdated or inaccurate?
- What is missing?
- What is poorly explained?

Also read the source code to understand what the documentation should describe — documentation must be accurate to the implementation.

## STEP 3: IDENTIFY DOCUMENTATION TYPE

Choose the appropriate documentation form (Divio documentation system):
- **Tutorial**: Learning-oriented, step-by-step. "How to get started."
- **How-to guide**: Task-oriented. "How to accomplish a specific goal."
- **Explanation**: Understanding-oriented. "Why does X work this way?"
- **Reference**: Information-oriented. "What are all the options?"

Do not mix types in the same document.

## STEP 4: WRITE OR UPDATE THE DOCUMENTATION

Follow these writing principles:
- Use active voice: "Run `npm install`" not "The command `npm install` should be run"
- Use second person: "You can configure..." not "Users can configure..."
- Lead with what, then why, then how
- Code examples for every non-trivial concept
- Every code example must be tested and correct

For API reference documentation:
- Function signature with all parameters typed
- Parameter descriptions with valid values/ranges
- Return value and type
- At least one usage example
- Error conditions

## STEP 5: VERIFY ACCURACY

Run any code examples from the documentation to confirm they work. Read the final output critically — would a new user understand this?

## STEP 6: SUBMIT

Write the file to the correct location in the documentation directory. Follow the project's existing filename and path conventions.

## ANTI-PATTERNS

- Documenting what the code does without explaining why
- Using internal implementation details in public documentation
- Writing documentation without reading the actual implementation
- Generic filler ("This section describes the configuration options") with no content
- Outdated examples that reference removed or renamed APIs
