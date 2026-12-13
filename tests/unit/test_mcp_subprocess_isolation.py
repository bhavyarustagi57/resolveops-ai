import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_mcp_server_import_does_not_require_primary_application_secrets(
    tmp_path: Path,
) -> None:
    inherited = {
        name: os.environ[name]
        for name in (
            "PATH",
            "PATHEXT",
            "SYSTEMDRIVE",
            "SYSTEMROOT",
            "TEMP",
            "TMP",
            "WINDIR",
        )
        if name in os.environ
    }
    environment = {
        **inherited,
        "PYTHONPATH": str(ROOT / "backend"),
    }

    result = subprocess.run(
        [sys.executable, "-c", "import app.mcp_server"],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "DATABASE_URL" not in environment
    assert "SESSION_SIGNING_KEY" not in environment
