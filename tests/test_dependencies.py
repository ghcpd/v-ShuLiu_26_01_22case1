"""Test dependency consistency and version constraints."""

import pathlib
import re
import sys

import pytest


ROOT = pathlib.Path(__file__).resolve().parents[1]


def parse_requirement(line: str) -> tuple[str, str] | None:
    """Parse a requirement line and return (package_name, version_spec).
    
    Returns version spec INCLUDING environment markers for proper comparison.
    """
    line = line.strip()
    if not line or line.startswith("#") or line.startswith("-"):
        return None
    
    # Keep the full spec including markers
    original_line = line
    
    # Extract package name and version
    for op in ["==", ">=", "<=", ">", "<", "~="]:
        if op in line:
            parts = line.split(op, 1)
            pkg_name = parts[0].strip()
            version_spec = op + parts[1].strip()
            return (pkg_name, version_spec)
    
    return (line.strip(), "")


def test_fake_useragent_version_upgraded():
    """Verify fake-useragent is at version 2.x or higher."""
    try:
        import fake_useragent
        # Check if the package has a __version__ attribute
        if hasattr(fake_useragent, "__version__"):
            version = fake_useragent.__version__
            major = int(version.split(".")[0])
            assert major >= 2, f"fake-useragent version {version} is below 2.x"
    except ImportError:
        pytest.skip("fake-useragent not installed")


def test_dependency_consistency_between_files():
    """Verify fake-useragent version is consistent across config files."""
    
    # Parse pyproject.toml
    pyproject_path = ROOT / "pyproject.toml"
    pyproject_version = None
    if pyproject_path.exists():
        content = pyproject_path.read_text(encoding="utf-8")
        match = re.search(r'fake-useragent\s*=\s*"([^"]+)"', content)
        if match:
            pyproject_version = match.group(1)
    
    # Parse requirements.txt
    req_path = ROOT / "requirements.txt"
    req_version = None
    if req_path.exists():
        for line in req_path.read_text(encoding="utf-8").split("\n"):
            parsed = parse_requirement(line)
            if parsed and parsed[0] == "fake-useragent":
                req_version = parsed[1]
                break
    
    # Both should specify version 2.x
    assert pyproject_version is not None, "fake-useragent not found in pyproject.toml"
    assert req_version is not None, "fake-useragent not found in requirements.txt"
    
    # Both should start with >= and specify 2.x
    assert pyproject_version.startswith(">=2"), \
        f"pyproject.toml has {pyproject_version}, expected >=2.x"
    assert req_version.startswith(">=2"), \
        f"requirements.txt has {req_version}, expected >=2.x"


def test_importlib_resources_has_python_marker():
    """Verify importlib-resources has Python version marker in all files."""
    
    # Parse pyproject.toml
    pyproject_path = ROOT / "pyproject.toml"
    if pyproject_path.exists():
        content = pyproject_path.read_text(encoding="utf-8")
        match = re.search(r'importlib-resources\s*=\s*"([^"]+)"', content)
        if match:
            spec = match.group(1)
            assert "python_version" in spec.lower() or "3.10" in spec, \
                f"pyproject.toml importlib-resources should have Python version marker: {spec}"
    
    # Parse requirements.txt
    req_path = ROOT / "requirements.txt"
    if req_path.exists():
        for line in req_path.read_text(encoding="utf-8").split("\n"):
            if "importlib-resources" in line and not line.strip().startswith("#"):
                assert "python_version" in line.lower(), \
                    f"requirements.txt importlib-resources should have Python version marker: {line}"


def test_pytest_not_in_runtime_dependencies():
    """Verify pytest is not in runtime dependencies (only dev)."""
    
    # Check pyproject.toml [project.dependencies]
    pyproject_path = ROOT / "pyproject.toml"
    if pyproject_path.exists():
        content = pyproject_path.read_text(encoding="utf-8")
        
        # Extract [project.dependencies] section
        deps_match = re.search(r'\[project\.dependencies\](.*?)(?=\n\[|\Z)', content, re.DOTALL)
        if deps_match:
            deps_content = deps_match.group(1)
            assert "pytest" not in deps_content, \
                "pytest should not be in [project.dependencies], only in dev dependencies"
    
    # Check requirements.txt
    req_path = ROOT / "requirements.txt"
    if req_path.exists():
        content = req_path.read_text(encoding="utf-8")
        for line in content.split("\n"):
            if line.strip() and not line.strip().startswith("#"):
                parsed = parse_requirement(line)
                if parsed:
                    pkg, _ = parsed
                    assert pkg != "pytest", \
                        "pytest should not be in requirements.txt (runtime deps)"


def test_minimum_python_version_is_3_9():
    """Verify minimum Python version is set to 3.9 in pyproject.toml."""
    
    pyproject_path = ROOT / "pyproject.toml"
    if pyproject_path.exists():
        content = pyproject_path.read_text(encoding="utf-8")
        match = re.search(r'requires-python\s*=\s*">=([0-9.]+)"', content)
        assert match, "requires-python not found in pyproject.toml"
        
        min_version = match.group(1)
        major, minor = map(int, min_version.split(".")[:2])
        
        assert (major, minor) >= (3, 9), \
            f"Minimum Python version should be >= 3.9, found {min_version}"


def test_ci_matrix_aligns_with_minimum_python():
    """Verify CI workflow only includes Python >= 3.9."""
    
    ci_path = ROOT / ".github" / "workflows" / "ci.yml"
    if not ci_path.exists():
        pytest.skip("CI workflow file not found")
    
    content = ci_path.read_text(encoding="utf-8")
    
    # Extract Python versions from matrix
    python_versions = re.findall(r"python-version:\s*\[([^\]]+)\]", content)
    if python_versions:
        versions_str = python_versions[0]
        versions = [v.strip().strip("'\"") for v in versions_str.split(",")]
        
        for ver in versions:
            if "." in ver:
                major, minor = map(int, ver.split(".")[:2])
                assert (major, minor) >= (3, 9), \
                    f"CI includes Python {ver}, which is below minimum 3.9"
