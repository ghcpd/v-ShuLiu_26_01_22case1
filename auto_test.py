"""Enhanced auto_test script for the dependency-upgrade minimal case.

This script performs:
* Virtual environment setup
* Dependency installation
* Consistency checks (version alignment, unused deps, CI matrix)
* Pytest execution
* Comprehensive logging with ANSI color codes

Exit codes:
  0 = all checks and tests passed
  1 = check or test failure
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
VENV_DIR = ROOT / ".venv"
LOGS_DIR = ROOT / "logs"
LOG_FILE = LOGS_DIR / "test_run.log"

# ANSI color codes
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
RESET = "\033[0m"
BOLD = "\033[1m"


def colored(text: str, color: str) -> str:
    """Return text wrapped in ANSI color codes."""
    # On Windows with certain encodings, avoid Unicode issues
    try:
        return f"{color}{text}{RESET}"
    except UnicodeEncodeError:
        return text


def log_to_file(message: str) -> None:
    """Append message to log file."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def log_section(title: str) -> None:
    """Log a section header."""
    message = f"\n{'=' * 70}\n{title}\n{'=' * 70}"
    log_to_file(message)
    print(colored(message, BOLD))


def run(cmd: list[str]) -> int:
    """Run a command and log output."""
    proc = subprocess.run(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
    )
    log_to_file("$ " + " ".join(cmd))
    log_to_file(proc.stdout)
    return proc.returncode


def ensure_venv() -> Path:
    """Create or get existing virtual environment."""
    if not VENV_DIR.exists():
        subprocess.check_call([sys.executable, "-m", "venv", str(VENV_DIR)])
    if sys.platform == "win32":
        python = VENV_DIR / "Scripts" / "python.exe"
    else:
        python = VENV_DIR / "bin" / "python"
    return python


def parse_version_spec(spec: str) -> tuple[str, str]:
    """Parse a dependency specifier into (package, version_constraint)."""
    # Handle environment markers like "; python_version < '3.10'"
    if ";" in spec:
        spec = spec.split(";")[0].strip()

    # Match package name and version
    match = re.match(r"^([a-zA-Z0-9_\-\.]+)\s*([>=<\!\~].*)?$", spec.strip())
    if match:
        package = match.group(1)
        version_spec = (match.group(2) or "").strip()
        return package.lower().replace("_", "-"), version_spec if version_spec else "any"
    return spec.lower(), "any"


def parse_requirements_file(path: Path) -> dict[str, str]:
    """Parse a requirements.txt file into {package: version_spec}."""
    result = {}
    if not path.exists():
        return result

    with path.open() as f:
        for line in f:
            line = line.strip()
            # Skip comments and empty lines
            if not line or line.startswith("#"):
                continue
            # Skip includes like "-r requirements.txt"
            if line.startswith("-"):
                continue

            pkg, version = parse_version_spec(line)
            if pkg:
                result[pkg] = version

    return result


def load_pyproject_dependencies() -> tuple[dict[str, str], dict[str, str]]:
    """Load dependencies from pyproject.toml."""
    pyproject_path = ROOT / "pyproject.toml"
    if not pyproject_path.exists():
        return {}, {}

    with open(pyproject_path, "rb") as f:
        data = tomllib.load(f)

    main_deps = {}
    dev_deps = {}

    # Parse [project.dependencies]
    # Note: tomllib parses the TOML format [key = "value"] as a dict
    project_deps = data.get("project", {}).get("dependencies", [])
    if isinstance(project_deps, dict):
        # Dict format from TOML: {pkg-name: version-spec}
        for pkg_name, version_spec in project_deps.items():
            pkg = pkg_name.lower().replace("_", "-")
            main_deps[pkg] = version_spec
    else:
        # List format
        for dep in project_deps:
            pkg, version = parse_version_spec(str(dep))
            if pkg:
                main_deps[pkg] = version

    # Parse [project.optional-dependencies.dev]
    optional_deps = data.get("project", {}).get("optional-dependencies", {})
    dev_list = optional_deps.get("dev", [])
    if isinstance(dev_list, dict):
        for pkg_name, version_spec in dev_list.items():
            pkg = pkg_name.lower().replace("_", "-")
            dev_deps[pkg] = version_spec
    else:
        # List format (arrays in TOML)
        for dep in dev_list:
            pkg, version = parse_version_spec(str(dep))
            if pkg:
                dev_deps[pkg] = version

    return main_deps, dev_deps


def check_version_consistency() -> bool:
    """Check version consistency across configuration files."""
    log_section("VERSION CONSISTENCY CHECK")

    pyproject_main, pyproject_dev = load_pyproject_dependencies()
    req_deps = parse_requirements_file(ROOT / "requirements.txt")
    req_dev_deps = parse_requirements_file(ROOT / "requirements-dev.txt")

    all_checks_passed = True

    # Check key packages: fake-useragent, importlib-resources
    key_packages = ["fake-useragent", "importlib-resources", "pytest", "pytest-cov"]

    for package in key_packages:
        versions = {}
        if package in pyproject_main:
            versions["pyproject.toml (main)"] = pyproject_main[package]
        if package in pyproject_dev:
            versions["pyproject.toml (dev)"] = pyproject_dev[package]
        if package in req_deps:
            versions["requirements.txt"] = req_deps[package]
        if package in req_dev_deps:
            versions["requirements-dev.txt"] = req_dev_deps[package]

        if not versions:
            continue

        message = f"\n{package}:"
        
        # For comparison, normalize versions by removing Python markers
        normalized_versions = {}
        for source, version_spec in versions.items():
            # Strip environment markers for comparison
            if ";" in version_spec:
                normalized_version = version_spec.split(";")[0].strip()
            else:
                normalized_version = version_spec
            normalized_versions[source] = normalized_version
        
        unique_versions = set(normalized_versions.values())

        if len(unique_versions) == 1:
            message += f" [PASS]"
            message += f" (consistent: {list(unique_versions)[0]})"
            for source in versions:
                message += f"\n  {source}: {versions[source]}"
        else:
            message += f" [FAIL]"
            message += " (inconsistent versions found)"
            for source in versions:
                message += f"\n  {source}: {versions[source]}"
            all_checks_passed = False

        log_to_file(message)
        print(message)

    return all_checks_passed


def check_unused_dependencies() -> bool:
    """Check for obviously unused dependencies."""
    log_section("UNUSED DEPENDENCIES CHECK")

    pyproject_main, pyproject_dev = load_pyproject_dependencies()
    all_deps = {**pyproject_main, **pyproject_dev}

    # Get installed packages
    python = ensure_venv()
    try:
        proc = subprocess.run(
            [str(python), "-m", "pip", "list", "--format", "json"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        installed = {pkg["name"].lower().replace("_", "-"): pkg["version"]
                     for pkg in json.loads(proc.stdout)}
    except Exception as e:
        message = f"Warning: Could not determine installed packages: {e}"
        log_to_file(message)
        print(colored(message, YELLOW))
        return True

    # Allowlist of acceptable "unused" packages (meta packages, test runners, etc.)
    allowlist = {
        "setuptools", "pip", "wheel", "pytest", "pytest-cov",
        "importlib-resources", "typing-extensions", "fake-useragent"
    }

    # Get imported packages from source and test files
    imported = set()
    src_files = list((ROOT / "src").rglob("*.py")) if (ROOT / "src").exists() else []
    test_files = list((ROOT / "tests").rglob("*.py")) if (ROOT / "tests").exists() else []
    all_py_files = src_files + test_files
    
    for py_file in all_py_files:
        try:
            content = py_file.read_text()
            # Simple regex to find imports (not comprehensive but good enough)
            imports = re.findall(r"^\s*(?:from|import)\s+([a-zA-Z0-9_\.]+)", content, re.MULTILINE)
            for imp in imports:
                pkg = imp.split(".")[0].lower().replace("_", "-")
                imported.add(pkg)
        except Exception:
            pass

    # Check for unused
    unused = []
    for pkg in all_deps:
        if pkg not in allowlist and pkg not in imported:
            unused.append(pkg)

    if not unused:
        message = f"{colored('[PASS]', GREEN)} No obvious unused dependencies found"
        log_to_file(message)
        print(message)
        return True
    else:
        message = f"{colored('[FAIL]', RED)} Found potentially unused dependencies:"
        for pkg in unused:
            message += f"\n  - {pkg}"
        log_to_file(message)
        print(message)
        return False


def check_ci_matrix_compatibility() -> bool:
    """Check that CI matrix matches declared minimum Python version."""
    log_section("CI MATRIX COMPATIBILITY CHECK")

    pyproject_path = ROOT / "pyproject.toml"
    ci_path = ROOT / ".github" / "workflows" / "ci.yml"

    if not pyproject_path.exists():
        message = "pyproject.toml not found"
        log_to_file(message)
        return True

    # Get minimum Python version from pyproject.toml
    with open(pyproject_path, "rb") as f:
        data = tomllib.load(f)

    python_requires = data.get("project", {}).get("requires-python", ">=3.8")
    # Extract minimum version (simplified)
    min_version_match = re.search(r">=(\d+\.\d+)", python_requires)
    if not min_version_match:
        message = "Could not parse requires-python field"
        log_to_file(message)
        return True

    min_version_str = min_version_match.group(1)
    min_version = tuple(map(int, min_version_str.split(".")))

    if not ci_path.exists():
        message = f"CI workflow not found, but minimum Python is {min_version_str}"
        log_to_file(message)
        print(colored(message, YELLOW))
        return True

    # Parse CI workflow
    with open(ci_path) as f:
        ci_content = f.read()

    # Extract Python versions from matrix
    version_matches = re.findall(r'python-version["\']?\s*:\s*\[\s*([^\]]+)\s*\]', ci_content)
    if not version_matches:
        # Try alternate format
        version_matches = re.findall(r'"(\d+\.\d+)"', ci_content)

    if not version_matches:
        message = "Could not parse Python versions from CI workflow"
        log_to_file(message)
        print(colored(message, YELLOW))
        return True

    # Parse all versions mentioned in CI
    ci_versions = set()
    for match in version_matches:
        for version_str in re.findall(r"\d+\.\d+", match):
            ci_versions.add(tuple(map(int, version_str.split("."))))

    # Check compatibility
    incompatible = [v for v in ci_versions if v < min_version]

    message = f"\nMinimum Python from pyproject.toml: {min_version_str}"
    message += f"\nPython versions in CI matrix: {sorted(ci_versions)}"

    if not incompatible:
        message += f"\n{colored('[PASS]', GREEN)} CI matrix is compatible"
        log_to_file(message)
        print(message)
        return True
    else:
        message += f"\n{colored('[FAIL]', RED)} CI matrix includes incompatible versions: {sorted(incompatible)}"
        log_to_file(message)
        print(message)
        return False


def main() -> int:
    """Main execution."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    if LOG_FILE.exists():
        LOG_FILE.unlink()

    log_to_file(f"{'=' * 70}")
    log_to_file(f"DEPENDENCY UPGRADE TEST RUN")
    log_to_file(f"{'=' * 70}\n")

    python = ensure_venv()

    # Upgrade pip
    log_section("SETUP: Upgrading pip")
    if run([str(python), "-m", "pip", "install", "--upgrade", "pip"]) != 0:
        log_to_file("ERROR: Failed to upgrade pip")
        print(colored("ERROR: Failed to upgrade pip", RED))
        return 1

    # Install dependencies
    log_section("SETUP: Installing dependencies")
    for req in ("requirements.txt", "requirements-dev.txt"):
        req_path = ROOT / req
        if req_path.exists():
            code = run([str(python), "-m", "pip", "install", "-r", str(req_path)])
            if code != 0:
                log_to_file(f"ERROR: Failed to install {req}")
                print(colored(f"ERROR: Failed to install {req}", RED))
                return code

    # Perform consistency checks
    checks_passed = True
    checks_passed &= check_version_consistency()
    checks_passed &= check_unused_dependencies()
    checks_passed &= check_ci_matrix_compatibility()

    # Run pytest
    log_section("PYTEST EXECUTION")
    test_code = run([str(python), "-m", "pytest", "-v"])

    # Final result
    log_section("FINAL RESULT")
    if checks_passed and test_code == 0:
        result_msg = colored("[PASS] TEST RESULT: PASSED", GREEN)
        with LOG_FILE.open("a") as f:
            f.write("TEST RESULT: PASSED\n")
        print(result_msg)
        return 0
    else:
        result_msg = colored("[FAIL] TEST RESULT: FAILED", RED)
        with LOG_FILE.open("a") as f:
            f.write("TEST RESULT: FAILED\n")
        print(result_msg)
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
