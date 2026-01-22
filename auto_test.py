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


import re
import sys
from typing import Dict, List, Tuple


def parse_pyproject(pyproject_path: Path) -> Dict[str, str]:
    data = pyproject_path.read_text(encoding="utf-8")
    out: Dict[str, str] = {}
    # requires-python
    m = re.search(r"requires-python\s*=\s*\">=([0-9.]+)\"", data)
    if m:
        out["requires-python"] = m.group(1)
    # fake-useragent
    m = re.search(r"fake-useragent\s*=\s*\"==([0-9.]+)\"", data)
    if m:
        out["fake-useragent"] = m.group(1)
    # importlib-resources
    m = re.search(r"importlib-resources\s*=\s*\"([^\"]+)\"", data)
    if m:
        out["importlib-resources"] = m.group(1)
    return out


def parse_requirements(req_path: Path) -> Dict[str, str]:
    text = req_path.read_text(encoding="utf-8")
    out: Dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        # match patterns like pkg==1.2.3 or pkg>=1.2
        m = re.match(r"([^=<>!~;\s]+)(?:([=<>!~]+)([^;\s]+))?", line)
        if m:
            name = m.group(1)
            op = m.group(2) or ""
            ver = m.group(3) or ""
            out[name] = (op + ver).strip()
    return out


def search_imports(paths: List[Path], pkg: str) -> bool:
    token = pkg.replace("-", "_")
    for p in paths:
        try:
            text = p.read_text(encoding="utf-8")
        except Exception:
            continue
        if token in text or pkg in text:
            return True
    return False


def perform_checks() -> Tuple[bool, List[str]]:
    issues: List[str] = []
    ok = True

    py = ROOT / "pyproject.toml"
    req = ROOT / "requirements.txt"
    req_dev = ROOT / "requirements-dev.txt"
    ci = ROOT / ".github/workflows/ci.yml"

    py_data = parse_pyproject(py)
    req_data = parse_requirements(req)
    req_dev_data = parse_requirements(req_dev)

    # VERSION CONSISTENCY
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write("=== VERSION CONSISTENCY ===\n")

    # fake-useragent
    fa_py = py_data.get("fake-useragent", "")
    fa_req = req_data.get("fake-useragent", "")
    fa_req_dev = req_dev_data.get("fake-useragent", "")
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"pyproject: fake-useragent {fa_py}\n")
        f.write(f"requirements: fake-useragent {fa_req}\n")
        f.write(f"requirements-dev: fake-useragent {fa_req_dev}\n")

    if not (fa_py and fa_req and fa_req_dev and fa_py == fa_req.strip("=") and fa_py == fa_req_dev.strip("=")):
        issues.append("fake-useragent versions are inconsistent across files")
        ok = False

    # importlib-resources
    ir_py = py_data.get("importlib-resources", "")
    ir_req = req_data.get("importlib-resources", "")
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"pyproject: importlib-resources {ir_py}\n")
        f.write(f"requirements: importlib-resources {ir_req}\n")

    if ">=6.0" not in (ir_py or ir_req):
        issues.append("importlib-resources should be >=6.0 for Python <3.10")
        ok = False

    # UNUSED DEPENDENCIES (simple heuristic)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write("=== UNUSED DEPENDENCIES ===\n")

    possible_unused: List[str] = []
    code_paths = [p for p in (ROOT / "src").rglob("*.py")] + [p for p in (ROOT / "tests").rglob("*.py")]

    for pkg in list(req_data.keys()):
        if pkg in ("pytest",):
            continue
        found = search_imports(code_paths, pkg)
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(f"pkg {pkg}: used={found}\n")
        if not found:
            possible_unused.append(pkg)

    if possible_unused:
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write("Possible unused dependencies: " + ", ".join(possible_unused) + "\n")

    # CI MATRIX
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write("=== CI MATRIX ===\n")
    ci_text = ci.read_text(encoding="utf-8")
    matrix = re.search(r"python-version:\s*\[([^\]]+)\]", ci_text)
    if matrix:
        versions = re.findall(r"\b3\.[0-9]+\b", matrix.group(1))
        # compare to pyproject min using tuple comparison (major, minor)
        py_min_parts = tuple(int(p) for p in py_data.get("requires-python", "3.9").split("."))
        versions_parts = [tuple(int(p) for p in v.split(".")) for v in versions]
        bad = [v for v, vp in zip(versions, versions_parts) if vp < py_min_parts]
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(f"CI python versions: {versions}\n")
        if bad:
            issues.append("CI matrix contains Python versions below pyproject's requires-python")
            ok = False

    return ok, issues


if __name__ == "__main__":  # pragma: no cover
    # Reset log
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    if LOG_FILE.exists():
        LOG_FILE.unlink()

    python = ensure_venv()

    # Upgrade pip inside the venv
    if run([str(python), "-m", "pip", "install", "--upgrade", "pip"]) != 0:
        print("\033[31mFailed to upgrade pip in virtualenv\033[0m")
        raise SystemExit(1)

    # Install runtime and dev dependencies
    for req in ("requirements.txt", "requirements-dev.txt"):
        req_path = ROOT / req
        if req_path.exists():
            code = run([str(python), "-m", "pip", "install", "-r", str(req_path)])
            if code != 0:
                print("\033[31mFailed to install dependencies\033[0m")
                raise SystemExit(code)

    # Run checks
    checks_ok, check_issues = perform_checks()

    # Run tests via pytest
    code = run([str(python), "-m", "pytest", "-q"]) 

    all_ok = checks_ok and (code == 0)

    # Summary to stdout and final log line
    if all_ok:
        print("\033[32mAll checks and tests passed\033[0m")
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write("TEST RESULT: PASSED\n")
        raise SystemExit(0)
    else:
        print("\033[31mSome checks or tests failed:\033[0m")
        for i in check_issues:
            print(" - " + i)
        if code != 0:
            print(" - pytest failed")
        with LOG_FILE.open("a", encoding="utf-8") as f:
            for i in check_issues:
                f.write("ISSUE: " + i + "\n")
            f.write(f"TEST RESULT: FAILED\n")
        raise SystemExit(1)
