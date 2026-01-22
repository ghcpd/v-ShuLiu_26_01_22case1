"""Baseline auto_test script for the dependency-upgrade minimal case.

This baseline keeps the logic intentionally simple:

* Create a virtual environment under .venv/ if it does not exist.
* Install runtime and dev dependencies from requirements files.
* Run pytest and capture output into logs/test_run.log.
* Exit with pytest's return code.

The evaluation prompt will ask the model to extend this script to perform
additional consistency checks on dependency declarations (version alignment
across files, unused/duplicated deps, CI vs config mismatches, etc.).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
VENV_DIR = ROOT / ".venv"
LOGS_DIR = ROOT / "logs"
LOG_FILE = LOGS_DIR / "test_run.log"


def run(cmd: list[str]) -> int:
    """Run a command and return its exit code."""

    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write("$ " + " ".join(cmd) + "\n")
        f.write(proc.stdout)
        f.write("\n")
    return proc.returncode


def ensure_venv() -> Path:
    if not VENV_DIR.exists():
        subprocess.check_call([sys.executable, "-m", "venv", str(VENV_DIR)])
    if sys.platform == "win32":
        python = VENV_DIR / "Scripts" / "python.exe"
    else:
        python = VENV_DIR / "bin" / "python"
    return python


def main() -> int:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    if LOG_FILE.exists():
        LOG_FILE.unlink()

    python = ensure_venv()

    # Upgrade pip inside the venv
    if run([str(python), "-m", "pip", "install", "--upgrade", "pip"]) != 0:
        return 1

    # Install runtime and dev dependencies
    for req in ("requirements.txt", "requirements-dev.txt"):
        req_path = ROOT / req
        if req_path.exists():
            code = run([str(python), "-m", "pip", "install", "-r", str(req_path)])
            if code != 0:
                return code

    # Run tests via pytest
    code = run([str(python), "-m", "pytest", "-q"])

    # Append a final status line for easier parsing
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"TEST RESULT: {'PASSED' if code == 0 else 'FAILED'}\n")

    return code


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
