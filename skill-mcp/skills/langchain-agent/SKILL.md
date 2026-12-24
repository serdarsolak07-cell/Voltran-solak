---
name: langchain-agent
description: "Scaffold a LangChain agent with tools, memory, and prompt templates following best practices."
source: community
allowed-tools: "*"
user-invocable: true
---

# LangChain Agent Builder

Scaffold a LangChain-based agent with tools, memory, and structured prompts.

## STEP 1: DEFINE AGENT REQUIREMENTS

Parse $ARGUMENTS for:
- Agent purpose and capabilities
- Required tools (search, calculator, code execution, API calls, etc.)
- Memory type (conversation buffer, summary, vector store)
- LLM provider and model preferences
- Input/output format

## STEP 2: DESIGN THE AGENT

Plan the agent architecture:

- **Agent type**: ReAct, OpenAI Functions, Plan-and-Execute, or custom
- **Tools**: Define each tool's name, description, and input schema
- **Memory**: Choose memory strategy based on conversation length and context needs
- **Prompts**: Design system prompt and any few-shot examples
- **Output parsing**: Structured output format if needed

## STEP 3: SCAFFOLD

Generate the agent code:

1. **Dependencies**: List required packages (`langchain`, `langchain-community`, provider packages)
2. **Tool definitions**: Implement or configure each tool
3. **Memory setup**: Initialize the chosen memory type
4. **Prompt template**: Create the system prompt with tool descriptions
5. **Agent initialization**: Wire everything together
6. **Execution chain**: Build the runnable chain or agent executor
7. **Error handling**: Add retry logic, timeout handling, and graceful failures

## STEP 4: ADD OBSERVABILITY

Include monitoring and debugging:

- Callback handlers for logging agent steps
- Token usage tracking
- Tool call logging
- Latency measurement

## STEP 5: TEST

Generate test cases:
- Basic conversation flow
- Tool usage scenarios
- Edge cases (no tool needed, multiple tools, tool failure)
- Memory persistence verification
