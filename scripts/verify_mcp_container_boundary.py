"""Verify the production MCP subprocess boundary in a built Linux image.

The caller supplies the restricted URL through its environment. The URL is forwarded by
name, never placed in the Docker command line or printed. No MCP tool or model provider is
called by this verifier.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

EXPECTED_CATALOG_SIZE = 11
RUNTIME_ROLE = "resolveops_mcp_runtime"

CONTAINER_CHECK = r"""
import asyncio
import json
import os
from uuid import UUID

from app.agent.mcp_client import ScopedMCPClient
from app.tools.context import ToolContext


async def main():
    if "DATABASE_URL" in os.environ or "SESSION_SIGNING_KEY" in os.environ:
        raise RuntimeError("primary application secrets entered the MCP verifier")
    context = ToolContext(
        session_id=UUID("00000000-0000-0000-0000-000000000001"),
        case_id=UUID("00000000-0000-0000-0000-000000000002"),
    )
    async with ScopedMCPClient(
        context,
        os.environ["MCP_READONLY_DATABASE_URL"],
        expected_database_role=os.environ["MCP_DATABASE_ROLE"],
    ) as client:
        print(json.dumps({
            "status": "PASS",
            "catalog_count": len(client.catalog()),
            "primary_application_secrets_absent": True,
        }, sort_keys=True))


asyncio.run(main())
"""


def main() -> int:
    image = os.environ.get("RESOLVEOPS_CONTAINER_IMAGE", "").strip()
    network = os.environ.get("RESOLVEOPS_CONTAINER_NETWORK", "").strip()
    readonly_url = os.environ.get("MCP_READONLY_DATABASE_URL", "")
    role = os.environ.get("MCP_DATABASE_ROLE", "")
    if not image or not network or not readonly_url or role != RUNTIME_ROLE:
        print(json.dumps({"status": "ERROR", "category": "invalid_verifier_input"}))
        return 2

    command = [
        "docker",
        "run",
        "--rm",
        "--network",
        network,
        "--env",
        "MCP_READONLY_DATABASE_URL",
        "--env",
        "MCP_DATABASE_ROLE",
        "--entrypoint",
        "python",
        image,
        "-c",
        CONTAINER_CHECK,
    ]
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=45,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        print(json.dumps({"status": "ERROR", "category": "container_execution_failure"}))
        return 1

    if completed.returncode != 0:
        print(json.dumps({"status": "ERROR", "category": "mcp_boundary_failure"}))
        return 1
    try:
        result = json.loads(completed.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError):
        print(json.dumps({"status": "ERROR", "category": "invalid_verifier_output"}))
        return 1
    if (
        result.get("status") != "PASS"
        or result.get("catalog_count") != EXPECTED_CATALOG_SIZE
        or result.get("primary_application_secrets_absent") is not True
    ):
        print(json.dumps({"status": "ERROR", "category": "mcp_boundary_assertion_failed"}))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
