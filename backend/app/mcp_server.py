"""Private stdio MCP server for the approved ResolveOps business tools."""

import asyncio
import json
import os
from dataclasses import dataclass
from uuid import UUID

import mcp.types as mcp_types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

from app.tools.context import ToolContext
from app.tools.database import create_readonly_tool_session_factory, execute_readonly_tool
from app.tools.registry import BUSINESS_TOOL_REGISTRY, ToolNotAllowedError


@dataclass(frozen=True, slots=True)
class MCPServerScope:
    context: ToolContext
    database_url: str
    expected_database_role: str

    @classmethod
    def from_environment(cls) -> "MCPServerScope":
        try:
            session_id = UUID(os.environ["RESOLVEOPS_MCP_SESSION_ID"])
            case_id = UUID(os.environ["RESOLVEOPS_MCP_CASE_ID"])
            database_url = os.environ["RESOLVEOPS_MCP_DATABASE_URL"]
            expected_database_role = os.environ["RESOLVEOPS_MCP_EXPECTED_ROLE"]
        except (KeyError, ValueError) as exc:
            raise RuntimeError("MCP authorization scope is missing or invalid") from exc
        return cls(
            context=ToolContext(session_id=session_id, case_id=case_id),
            database_url=database_url,
            expected_database_role=expected_database_role,
        )


def _protocol_tools() -> list[mcp_types.Tool]:
    return [
        mcp_types.Tool(
            name=item["name"],
            description=item["description"],
            inputSchema=item["inputSchema"],
            outputSchema=item["outputSchema"],
            annotations=mcp_types.ToolAnnotations(
                readOnlyHint=True,
                destructiveHint=False,
                idempotentHint=True,
                openWorldHint=False,
            ),
        )
        for item in BUSINESS_TOOL_REGISTRY.export_catalog()
    ]


def create_mcp_server(scope: MCPServerScope) -> Server:
    session_factory = create_readonly_tool_session_factory(
        scope.database_url, expected_role=scope.expected_database_role
    )

    async def list_tools(_ctx, _params) -> mcp_types.ListToolsResult:
        return mcp_types.ListToolsResult(tools=_protocol_tools(), cacheScope="private", ttlMs=0)

    async def call_tool(_ctx, params: mcp_types.CallToolRequestParams) -> mcp_types.CallToolResult:
        arguments = params.arguments or {}
        try:
            result = await asyncio.to_thread(
                execute_readonly_tool,
                scope.context,
                params.name,
                arguments,
                session_factory=session_factory,
                expected_role=scope.expected_database_role,
            )
        except ToolNotAllowedError:
            message = "Tool is not allowlisted"
            return mcp_types.CallToolResult(
                content=[mcp_types.TextContent(text=message)],
                structuredContent={"error": {"code": "TOOL_NOT_ALLOWED", "message": message}},
                isError=True,
            )

        payload = result.model_dump(mode="json")
        return mcp_types.CallToolResult(
            content=[mcp_types.TextContent(text=json.dumps(payload, separators=(",", ":")))],
            structuredContent=payload,
            isError=False,
        )

    return Server(
        "resolveops-business-tools",
        version="1.0.0",
        description="Read-only, session-scoped procurement evidence tools",
        on_list_tools=list_tools,
        on_call_tool=call_tool,
    )


async def serve() -> None:
    server = create_mcp_server(MCPServerScope.from_environment())
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


if __name__ == "__main__":
    asyncio.run(serve())
