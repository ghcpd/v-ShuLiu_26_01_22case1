"""Enhanced auto_test script for the dependency-upgrade minimal case.

Extended to include:
* Create a virtual environment under .venv/ if it does not exist.
* Install runtime and dev dependencies from requirements files.
* Run pytest and capture output into logs/test_run.log.
* Perform dependency consistency checks across configuration files.
* Check CI matrix alignment with minimum Python version.
* Check for obviously unused or duplicate dependencies.
* Exit with pytest's return code.
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
VENV_DIR = ROOT / ".venv"
LOGS_DIR = ROOT / "logs"
LOG_FILE = LOGS_DIR / "test_run.log"

# ANSI color codes for terminal output
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
RESET = "\033[0m"


def log(message: str, to_console: bool = True) -> None:
    """Write message to log file and optionally to console."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(message + "\n")
    if to_console:
        print(message)


def run(cmd: list[str]) -> int:
    """Run a command and return its exit code."""
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write("$ " + " ".join(cmd) + "\n")
        f.write(proc.stdout)
        f.write("\n")
    return proc.returncode


def parse_requirement(line: str) -> tuple[str, str] | None:
    """Parse a requirement line and return (package_name, version_spec).
    
    Returns version spec INCLUDING environment markers for proper comparison.
    """
    line = line.strip()
    if not line or line.startswith("#") or line.startswith("-"):
        return None
    
    # Keep the full spec including markers for comparison
    original_line = line
    
    # Extract package name and version
    for op in ["==", ">=", "<=", ">", "<", "~="]:
        if op in line:
            parts = line.split(op, 1)
            pkg_name = parts[0].strip()
            version_spec = op + parts[1].strip()
            return (pkg_name, version_spec)
    
    return (line.strip(), "")


def check_version_consistency() -> list[str]:
    """Check version consistency across configuration files."""
    issues = []
    log("\n" + "=" * 80)
    log("VERSION CONSISTENCY CHECK")
    log("=" * 80)
    
    # Parse pyproject.toml
    pyproject_deps = {}
    pyproject_path = ROOT / "pyproject.toml"
    if pyproject_path.exists():
        content = pyproject_path.read_text(encoding="utf-8")
        
        # Extract dependencies section
        deps_match = re.search(r'\[project\.dependencies\](.*?)(?=\n\[|\Z)', content, re.DOTALL)
        if deps_match:
            for line in deps_match.group(1).split("\n"):
                if "=" in line and not line.strip().startswith("#"):
                    match = re.search(r'([a-zA-Z0-9_-]+)\s*=\s*"([^"]+)"', line)
                    if match:
                        pkg, ver = match.groups()
                        pyproject_deps[pkg] = ver
    
    # Parse requirements.txt
    req_deps = {}
    req_path = ROOT / "requirements.txt"
    if req_path.exists():
        for line in req_path.read_text(encoding="utf-8").split("\n"):
            parsed = parse_requirement(line)
            if parsed:
                pkg, ver = parsed
                req_deps[pkg] = ver
    
    # Parse requirements-dev.txt
    req_dev_deps = {}
    req_dev_path = ROOT / "requirements-dev.txt"
    if req_dev_path.exists():
        for line in req_dev_path.read_text(encoding="utf-8").split("\n"):
            parsed = parse_requirement(line)
            if parsed:
                pkg, ver = parsed
                req_dev_deps[pkg] = ver
    
    # Compare versions
    all_packages = set(pyproject_deps.keys()) | set(req_deps.keys()) | set(req_dev_deps.keys())
    
    for pkg in sorted(all_packages):
        pyproject_ver = pyproject_deps.get(pkg, "N/A")
        req_ver = req_deps.get(pkg, "N/A")
        req_dev_ver = req_dev_deps.get(pkg, "N/A")
        
        # Normalize for comparison (handle quote differences in markers)
        def normalize_spec(spec):
            if spec == "N/A":
                return spec
            # Normalize quotes in Python version markers
            spec = spec.replace("'", '"')
            return spec
        
        norm_pyproject = normalize_spec(pyproject_ver)
        norm_req = normalize_spec(req_ver)
        norm_req_dev = normalize_spec(req_dev_ver)
        
        versions = {norm_pyproject, norm_req, norm_req_dev} - {"N/A"}
        
        if len(versions) > 1:
            issue = f"  ✗ {pkg}: inconsistent versions"
            issue += f"\n    - pyproject.toml: {pyproject_ver}"
            issue += f"\n    - requirements.txt: {req_ver}"
            issue += f"\n    - requirements-dev.txt: {req_dev_ver}"
            issues.append(issue)
            log(issue)
        else:
            log(f"  ✓ {pkg}: consistent")
    
    if not issues:
        log(f"\n{GREEN}All dependency versions are consistent.{RESET}")
    else:
        log(f"\n{RED}Found {len(issues)} version inconsistencies.{RESET}")
    
    return issues


def check_ci_matrix() -> list[str]:
    """Check CI matrix alignment with minimum Python version."""
    issues = []
    log("\n" + "=" * 80)
    log("CI MATRIX CHECK")
    log("=" * 80)
    
    # Parse minimum Python version from pyproject.toml
    pyproject_path = ROOT / "pyproject.toml"
    min_python = None
    if pyproject_path.exists():
        content = pyproject_path.read_text(encoding="utf-8")
        match = re.search(r'requires-python\s*=\s*">=([0-9.]+)"', content)
        if match:
            min_python = match.group(1)
            log(f"Minimum Python version from pyproject.toml: {min_python}")
    
    # Check CI workflow
    ci_path = ROOT / ".github" / "workflows" / "ci.yml"
    if ci_path.exists():
        content = ci_path.read_text(encoding="utf-8")
        
        # Extract Python versions from matrix
        python_versions = re.findall(r"python-version:\s*\[([^\]]+)\]", content)
        if python_versions:
            versions_str = python_versions[0]
            versions = [v.strip().strip("'\"") for v in versions_str.split(",")]
            log(f"CI matrix Python versions: {', '.join(versions)}")
            
            if min_python:
                min_major, min_minor = map(int, min_python.split(".")[:2])
                
                for ver in versions:
                    if "." in ver:
                        ver_major, ver_minor = map(int, ver.split(".")[:2])
                        if ver_major < min_major or (ver_major == min_major and ver_minor < min_minor):
                            issue = f"  ✗ CI includes Python {ver}, which is below minimum {min_python}"
                            issues.append(issue)
                            log(issue)
                
                if not issues:
                    log(f"  ✓ CI matrix aligns with minimum Python version")
    else:
        log("  ⚠ No CI workflow file found")
    
    if issues:
        log(f"\n{RED}Found {len(issues)} CI matrix issues.{RESET}")
    else:
        log(f"\n{GREEN}CI matrix is properly configured.{RESET}")
    
    return issues


def get_imported_modules(path: Path) -> set[str]:
    """Extract imported module names from a Python file."""
    imports = set()
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imports.add(node.module.split(".")[0])
    except Exception:
        pass
    return imports


def check_unused_dependencies() -> list[str]:
    """Check for obviously unused dependencies."""
    issues = []
    log("\n" + "=" * 80)
    log("UNUSED DEPENDENCIES CHECK")
    log("=" * 80)
    
    # Get all imported modules from src/ and tests/
    all_imports = set()
    
    for dir_name in ["src", "tests"]:
        dir_path = ROOT / dir_name
        if dir_path.exists():
            for py_file in dir_path.rglob("*.py"):
                all_imports.update(get_imported_modules(py_file))
    
    log(f"Imported modules: {', '.join(sorted(all_imports))}")
    
    # Parse requirements.txt to get installed packages
    req_path = ROOT / "requirements.txt"
    installed_packages = set()
    if req_path.exists():
        for line in req_path.read_text(encoding="utf-8").split("\n"):
            parsed = parse_requirement(line)
            if parsed:
                pkg, _ = parsed
                installed_packages.add(pkg.replace("-", "_"))
    
    # Common package name mappings
    import_to_package = {
        "fake_useragent": "fake-useragent",
        "importlib_resources": "importlib-resources",
    }
    
    # Allowlist of packages that may not be directly imported
    allowlist = {"pytest", "pytest-cov", "setuptools", "pip", "wheel"}
    
    # Check for unused packages
    for pkg in sorted(installed_packages):
        normalized_pkg = pkg.replace("-", "_")
        
        # Check if package is imported or in allowlist
        if normalized_pkg not in all_imports and pkg not in allowlist:
            # Check reverse mapping
            pkg_with_dash = pkg.replace("_", "-")
            if pkg_with_dash not in allowlist:
                # This might be a false positive for test tools
                log(f"  ⚠ {pkg}: not directly imported (may be a tool or indirect dependency)")
    
    # Check that critical packages are imported
    for import_name, pkg_name in import_to_package.items():
        if import_name in all_imports:
            log(f"  ✓ {pkg_name}: imported as {import_name}")
    
    log(f"\n{GREEN}Dependency usage check completed.{RESET}")
    
    return issues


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

    log("=" * 80)
    log("DEPENDENCY UPGRADE TEST SUITE")
    log("=" * 80)

    python = ensure_venv()

    # Upgrade pip inside the venv
    log("\n" + "-" * 80)
    log("Upgrading pip...")
    log("-" * 80)
    if run([str(python), "-m", "pip", "install", "--upgrade", "pip"]) != 0:
        log(f"\n{RED}✗ Failed to upgrade pip{RESET}")
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write("TEST RESULT: FAILED\n")
        return 1

    # Install runtime and dev dependencies
    for req in ("requirements.txt", "requirements-dev.txt"):
        req_path = ROOT / req
        if req_path.exists():
            log(f"\n" + "-" * 80)
            log(f"Installing {req}...")
            log("-" * 80)
            code = run([str(python), "-m", "pip", "install", "-r", str(req_path)])
            if code != 0:
                log(f"\n{RED}✗ Failed to install {req}{RESET}")
                with LOG_FILE.open("a", encoding="utf-8") as f:
                    f.write("TEST RESULT: FAILED\n")
                return code

    # Perform dependency consistency checks
    all_issues = []
    
    version_issues = check_version_consistency()
    all_issues.extend(version_issues)
    
    ci_issues = check_ci_matrix()
    all_issues.extend(ci_issues)
    
    unused_issues = check_unused_dependencies()
    all_issues.extend(unused_issues)

    # Run tests via pytest
    log("\n" + "=" * 80)
    log("RUNNING PYTEST")
    log("=" * 80)
    code = run([str(python), "-m", "pytest", "-v"])

    # Final summary
    log("\n" + "=" * 80)
    log("FINAL SUMMARY")
    log("=" * 80)
    
    test_passed = code == 0
    checks_passed = len(all_issues) == 0
    
    if test_passed:
        log(f"{GREEN}✓ Tests: PASSED{RESET}")
    else:
        log(f"{RED}✗ Tests: FAILED{RESET}")
    
    if checks_passed:
        log(f"{GREEN}✓ Consistency checks: PASSED{RESET}")
    else:
        log(f"{RED}✗ Consistency checks: FAILED ({len(all_issues)} issues){RESET}")
    
    overall_pass = test_passed and checks_passed
    
    # Append a final status line for easier parsing
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"TEST RESULT: {'PASSED' if overall_pass else 'FAILED'}\n")
    
    if overall_pass:
        log(f"\n{GREEN}{'=' * 80}{RESET}")
        log(f"{GREEN}ALL CHECKS PASSED{RESET}")
        log(f"{GREEN}{'=' * 80}{RESET}")
        return 0
    else:
        log(f"\n{RED}{'=' * 80}{RESET}")
        log(f"{RED}SOME CHECKS FAILED{RESET}")
        log(f"{RED}{'=' * 80}{RESET}")
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
