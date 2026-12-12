# MCP integration guide

ResolveOps uses the official Python MCP SDK 2.2.0 over private stdio. The server has no listening
port. `ScopedMCPClient` launches one subprocess for one investigation and closes it when the
context exits.

## Trust and transport

The parent process passes only a minimal environment plus three server-owned values:

- authorized demo-session UUID;
- authorized case UUID; and
- independently created, fail-closed `resolveops_mcp_runtime` database URL in production.

Credentials never appear in command arguments. The Gemini key and browser session secret are not
inherited. Child stderr is directed to the operating-system null sink, and stdout is reserved for
MCP framing. PostgreSQL RLS is set transaction-locally for every call, so pooled connections do
not retain another session's scope.

The low-level SDK server is used because it can publish the registry's exact input and output JSON
Schemas. `tools/list` returns only the 11 approved read-only tools. Every tool is annotated
read-only, non-destructive, idempotent, and closed-world. Unknown names return a protocol error;
there is no dynamic import, arbitrary SQL, filesystem, shell, network, approval, or mutation tool.

The production sequence is real protocol communication:

1. launch the scoped subprocess;
2. initialize the MCP session;
3. call `tools/list`;
4. compare and retain the discovered catalog;
5. validate model arguments client-side;
6. call the selected tool through MCP;
7. validate structured content against the discovered output schema; and
8. return the validated result to Gemini.

Run the protocol tests with:

```powershell
uv run pytest -q tests/integration/test_mcp_protocol.py
```

Run one authorized live investigation with:

```powershell
$env:PYTHONPATH="backend"
uv run python scripts/run_investigation.py --case RO-01
```

MCP 2.0.0's runtime required explicitly wrapping `StdioServerParameters` in `stdio_client(...)`
despite its constructor annotation. That official transport form remains in use after upgrading to
security-fixed MCP 2.2.0.

Sources:

- [Official MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [MCP Python client](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/client/index.md)
- [MCP stdio transport](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/client/transports.md)
