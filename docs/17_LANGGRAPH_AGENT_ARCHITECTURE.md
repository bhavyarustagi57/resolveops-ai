# LangGraph investigation agent architecture

Prompt 4 implements one bounded `StateGraph` in `app.agent.runtime`. The model chooses tools;
the graph enforces lifecycle, budgets, validation, and termination. There are no case-label or
scenario-to-tool mappings in production code.

```mermaid
flowchart TD
  START --> MODEL[Model invocation]
  MODEL -->|native calls| TOOLS[Validate and call MCP]
  TOOLS --> MODEL
  MODEL -->|JSON result| FINAL[Strict output and evidence validation]
  FINAL -->|one repair allowed| MODEL
  FINAL -->|valid| END
  MODEL -->|failure or budget| END
  TOOLS -->|failure or budget| END
```

## Typed state

`AgentState` carries the run ID, trusted `ToolContext`, objective, bounded factual messages,
pending native tool calls and responses, tool history, retrieved evidence references, exact
financial claims, action eligibility, validated output, counters, timings, repair count, and
terminal status. Provider message ordering and function call identifiers are preserved by the
Gemini adapter. Private model reasoning is neither requested nor persisted.

The nodes are:

1. `model` checks model-call, token, context-size, graph-step, and wall-clock headroom before a
   provider request, then records actual latency and provider-reported usage.
2. `tools` validates names and arguments against MCP-discovered schemas, invokes every approved
   request through stdio MCP, validates the output schema, bounds result size, and accumulates
   evidence.
3. `finalize` applies strict Pydantic validation, resolves all evidence references, verifies exact
   financial claims and action eligibility, and permits one counted structured-output repair.

Starting limits are 10 model calls, 12 tool calls, 30 graph steps, 24,000 reported tokens, 1,600
provider output tokens per call, 120,000 context bytes, 32,000 bytes per tool result, one repair,
and 120 seconds. Reported-token enforcement is post-call because Gemini reports actual use only
after a request. The provider-side output-token limit is distinct.

The direct `google-genai` adapter is intentionally narrow. Adding a provider framework would add
another tool abstraction without improving this one-provider assignment. Deterministic tests use
a controlled implementation of the same provider protocol.

Sources:

- [LangGraph graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [LangGraph control flow and recursion limits](https://docs.langchain.com/oss/python/langgraph/graph-api-control-flow)
- [Google Gen AI Python SDK function calling](https://googleapis.github.io/python-genai/)
