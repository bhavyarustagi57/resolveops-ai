import os
import sys
from contextlib import ExitStack, suppress
from pathlib import Path
from types import TracebackType
from typing import Any

from jsonschema import Draft202012Validator
from mcp import Client, StdioServerParameters, stdio_client
from mcp.types import Tool
from sqlalchemy.engine import make_url

from app.tools.context import ToolContext


class MCPProtocolError(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        diagnostic_category: str = "MCP_PROTOCOL_FAILURE",
    ) -> None:
        super().__init__(message)
        self.diagnostic_category = diagnostic_category


class ScopedMCPClient:
    """One private stdio subprocess bound to one trusted investigation scope."""

    def __init__(
        self,
        context: ToolContext,
        database_url: str,
        *,
        expected_database_role: str | None = None,
        root: Path | None = None,
        tool_timeout_seconds: float = 20,
    ) -> None:
        self.context = context
        self.database_url = database_url
        self.expected_database_role = expected_database_role or make_url(database_url).username
        if not self.expected_database_role:
            raise ValueError("MCP database role is required")
        self.root = root or Path(__file__).resolve().parents[3]
        self.tool_timeout_seconds = tool_timeout_seconds
        self._client: Client | None = None
        self._resources = ExitStack()
        self._devnull = None
        self.tools: dict[str, Tool] = {}

    async def __aenter__(self) -> "ScopedMCPClient":
        parameters = StdioServerParameters(
            command=sys.executable,
            args=["-m", "app.mcp_server"],
            cwd=self.root,
            env={
                "PYTHONPATH": str(self.root / "backend"),
                "RESOLVEOPS_MCP_SESSION_ID": str(self.context.session_id),
                "RESOLVEOPS_MCP_CASE_ID": str(self.context.case_id),
                "RESOLVEOPS_MCP_DATABASE_URL": self.database_url,
                "RESOLVEOPS_MCP_EXPECTED_ROLE": self.expected_database_role,
            },
        )
        self._devnull = self._resources.enter_context(
            open(os.devnull, "w", encoding="utf-8")  # noqa: SIM115 - owned by ExitStack
        )
        self._client = Client(
            stdio_client(parameters, errlog=self._devnull),
            cache=None,
            mode="legacy",
            read_timeout_seconds=self.tool_timeout_seconds,
        )
        client_entered = False
        try:
            await self._client.__aenter__()
            client_entered = True
            discovered = await self._client.list_tools()
        except Exception as exc:
            if client_entered:
                with suppress(Exception):
                    await self._client.__aexit__(type(exc), exc, exc.__traceback__)
            self._resources.close()
            raise MCPProtocolError(
                "MCP subprocess initialization failed",
                diagnostic_category="MCP_SUBPROCESS_INITIALIZATION_FAILURE",
            ) from exc
        self.tools = {tool.name: tool for tool in discovered.tools}
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        try:
            if self._client is not None:
                await self._client.__aexit__(exc_type, exc, traceback)
        finally:
            if self._devnull is not None:
                self._resources.close()

    def catalog(self) -> list[dict[str, Any]]:
        return [
            {
                "name": tool.name,
                "description": tool.description or "",
                "inputSchema": tool.input_schema,
                "outputSchema": tool.output_schema,
            }
            for tool in self.tools.values()
        ]

    async def call(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if self._client is None:
            raise RuntimeError("MCP client is not connected")
        tool = self.tools.get(name)
        if tool is None:
            raise MCPProtocolError("Tool is not present in the approved MCP catalog")
        errors = sorted(Draft202012Validator(tool.input_schema).iter_errors(arguments), key=str)
        if errors:
            raise MCPProtocolError("MCP tool arguments failed client validation")
        result = await self._client.call_tool(
            name,
            arguments,
            read_timeout_seconds=self.tool_timeout_seconds,
        )
        if result.is_error or not isinstance(result.structured_content, dict):
            raise MCPProtocolError("MCP tool execution failed")
        if tool.output_schema is None:
            raise MCPProtocolError("MCP tool has no output schema")
        output_errors = sorted(
            Draft202012Validator(tool.output_schema).iter_errors(result.structured_content),
            key=str,
        )
        if output_errors:
            raise MCPProtocolError("MCP tool result failed client validation")
        return result.structured_content
