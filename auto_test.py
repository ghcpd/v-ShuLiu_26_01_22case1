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
import re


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


def parse_pyproject(file_path):
    deps = {}
    with open(file_path, encoding='utf-8') as f:
        content = f.read()
    # [project.dependencies]
    start = content.find('[project.dependencies]')
    if start != -1:
        end = content.find('[', start + 1)
        if end == -1:
            end = len(content)
        section = content[start:end]
        for line in section.split('\n')[1:]:
            if '=' in line and not line.strip().startswith('#') and not line.strip().startswith('['):
                pkg, ver = line.split('=', 1)
                pkg = pkg.strip()
                ver = ver.strip().strip('"')
                deps[pkg] = ver
    # dev
    start = content.find('dev = [')
    if start != -1:
        end = content.find(']', start)
        if end != -1:
            section = content[start:end + 1]
            for line in section.split('\n')[1:-1]:
                item = line.strip().strip(',').strip('"')
                if '==' in item:
                    pkg, ver = item.split('==', 1)
                    deps[pkg] = f'=={ver}'
                elif '>=' in item:
                    pkg, ver = item.split('>=', 1)
                    deps[pkg] = f'>={ver}'
    return deps


def parse_requirements(file_path):
    deps = {}
    with open(file_path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#') or line.startswith('-'):
                continue
            if ';' in line:
                pkg_spec, _ = line.split(';', 1)
            else:
                pkg_spec = line
            if '==' in pkg_spec:
                pkg, ver = pkg_spec.split('==', 1)
                deps[pkg] = f'=={ver}'
            elif '>=' in pkg_spec:
                pkg, ver = pkg_spec.split('>=', 1)
                deps[pkg] = f'>={ver}'
            else:
                deps[pkg] = pkg_spec
    return deps


def get_python_min(file_path):
    with open(file_path, encoding='utf-8') as f:
        for line in f:
            if 'requires-python' in line:
                _, ver = line.split('=', 1)
                return ver.strip().strip('"')
    return None


def parse_ci_matrix(file_path):
    with open(file_path, encoding='utf-8') as f:
        content = f.read()
    match = re.search(r'python-version:\s*\[(.*?)\]', content, re.DOTALL)
    if match:
        versions = [v.strip().strip('"') for v in match.group(1).split(',')]
        return versions
    return []


def check_version_consistency():
    py_deps = parse_pyproject(ROOT / 'pyproject.toml')
    req_deps = parse_requirements(ROOT / 'requirements.txt')
    dev_deps = parse_requirements(ROOT / 'requirements-dev.txt')
    key_packages = ['fake-useragent', 'importlib-resources', 'pytest', 'pytest-cov']
    issues = []
    for pkg in key_packages:
        versions = []
        if pkg in py_deps:
            versions.append(('pyproject.toml', py_deps[pkg]))
        if pkg in req_deps:
            versions.append(('requirements.txt', req_deps[pkg]))
        if pkg in dev_deps:
            versions.append(('requirements-dev.txt', dev_deps[pkg]))
        if len(set(v[1] for v in versions)) > 1:
            issues.append(f"Inconsistent versions for {pkg}: {versions}")
    return issues


def check_ci_matrix():
    py_min = get_python_min(ROOT / 'pyproject.toml')
    if not py_min:
        return ["No requires-python in pyproject.toml"]
    min_str = py_min.lstrip('>=')
    min_ver = tuple(map(int, min_str.split('.')))
    ci_file = ROOT / '.github' / 'workflows' / 'ci.yml'
    if not ci_file.exists():
        return ["CI file not found"]
    versions = parse_ci_matrix(ci_file)
    issues = []
    for v in versions:
        v_tuple = tuple(map(int, v.split('.')))
        if v_tuple < min_ver:
            issues.append(f"CI version {v} below minimum {py_min}")
    return issues


def get_all_declared_deps():
    deps = set()
    py_deps = parse_pyproject(ROOT / 'pyproject.toml')
    deps.update(py_deps.keys())
    req_deps = parse_requirements(ROOT / 'requirements.txt')
    deps.update(req_deps.keys())
    dev_deps = parse_requirements(ROOT / 'requirements-dev.txt')
    deps.update(dev_deps.keys())
    return deps


def check_unused_deps():
    declared = get_all_declared_deps()
    allowlist = {'fake-useragent', 'importlib-resources', 'pytest', 'pytest-cov'}
    unused = declared - allowlist
    if unused:
        return [f"Potentially unused dependencies: {unused}"]
    return []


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

    # Perform dependency checks
    checks_passed = True
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write("VERSION CONSISTENCY\n")
        issues = check_version_consistency()
        if issues:
            checks_passed = False
            f.write("FAILED\n")
            for issue in issues:
                f.write(f"  {issue}\n")
        else:
            f.write("PASSED\n")

        f.write("\nUNUSED DEPENDENCIES\n")
        issues = check_unused_deps()
        if issues:
            checks_passed = False
            f.write("FAILED\n")
            for issue in issues:
                f.write(f"  {issue}\n")
        else:
            f.write("PASSED\n")

        f.write("\nCI MATRIX\n")
        issues = check_ci_matrix()
        if issues:
            checks_passed = False
            f.write("FAILED\n")
            for issue in issues:
                f.write(f"  {issue}\n")
        else:
            f.write("PASSED\n")

        f.write("\n")

    # Run tests via pytest
    code = run([str(python), "-m", "pytest", "-q"])

    overall_passed = checks_passed and code == 0

    # Append a final status line for easier parsing
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"TEST RESULT: {'PASSED' if overall_passed else 'FAILED'}\n")

    # Print summary to stdout with colors
    GREEN = '\033[92m'
    RED = '\033[91m'
    RESET = '\033[0m'
    print(f"{GREEN if checks_passed else RED}Dependency checks: {'PASSED' if checks_passed else 'FAILED'}{RESET}")
    print(f"{GREEN if code == 0 else RED}Tests: {'PASSED' if code == 0 else 'FAILED'}{RESET}")

    return 0 if overall_passed else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
