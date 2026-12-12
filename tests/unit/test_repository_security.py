import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_local_credentials_and_environment_are_git_ignored() -> None:
    result = subprocess.run(
        ["git", "check-ignore", ".env", ".venv/", "local.key"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    assert set(result.stdout.splitlines()) == {".env", ".venv/", "local.key"}
