import json
import subprocess
from pathlib import Path
from runpy import run_path

import pytest

ROOT = Path(__file__).resolve().parents[2]
VERIFIER = run_path(str(ROOT / "scripts/verify_mcp_container_boundary.py"))
main = VERIFIER["main"]


def _configure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RESOLVEOPS_CONTAINER_IMAGE", "resolveops-ai:test")
    monkeypatch.setenv("RESOLVEOPS_CONTAINER_NETWORK", "resolveops-ai_backend")
    monkeypatch.setenv(
        "MCP_READONLY_DATABASE_URL",
        "postgresql://resolveops_mcp_runtime:synthetic-secret@postgres/resolveops",
    )
    monkeypatch.setenv("MCP_DATABASE_ROLE", "resolveops_mcp_runtime")


def test_container_verifier_passes_secrets_by_environment_name_only(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _configure(monkeypatch)

    def complete(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        rendered = " ".join(command)
        assert "synthetic-secret" not in rendered
        assert "DATABASE_URL" not in command
        assert "SESSION_SIGNING_KEY" not in command
        return subprocess.CompletedProcess(
            command,
            0,
            stdout=json.dumps(
                {
                    "status": "PASS",
                    "catalog_count": 11,
                    "primary_application_secrets_absent": True,
                }
            ),
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", complete)

    assert main() == 0
    assert json.loads(capsys.readouterr().out)["status"] == "PASS"


def test_container_verifier_never_prints_raw_subprocess_errors(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _configure(monkeypatch)
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args[0],
            1,
            stdout="",
            stderr="postgresql://runtime:should-never-appear@example.invalid/database",
        ),
    )

    assert main() == 1
    output = capsys.readouterr().out
    assert json.loads(output) == {"status": "ERROR", "category": "mcp_boundary_failure"}
    assert "should-never-appear" not in output
