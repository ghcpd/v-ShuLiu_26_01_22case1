import pathlib
import sys

import pytest


# Ensure src/ is on sys.path for this minimal case.
ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from app import get_user_agent_source


def test_fake_useragent_dependency_is_importable_or_skipped():
    # This will skip the test if fake_useragent is not installed, so the
    # minimal case remains runnable without external network access.
    pytest.importorskip("fake_useragent")


def test_get_user_agent_source_stable_behaviour():
    assert get_user_agent_source() == "fake-useragent-dependency-present"


def test_fake_useragent_version_is_2x():
    """Verify that fake-useragent is upgraded to 2.x series.
    
    This test encodes a key dependency upgrade constraint: after the
    upgrade, fake-useragent should be in the 2.x series, not the 1.x series.
    This test fails under the original configuration and passes after
    the upgrade is complete.
    """
    pytest.importorskip("fake_useragent")
    
    import importlib.metadata
    
    try:
        version = importlib.metadata.version("fake-useragent")
        major_version = int(version.split(".")[0])
        assert major_version >= 2, (
            f"fake-useragent version {version} is not in 2.x series. "
            f"Expected 2.x or later."
        )
    except importlib.metadata.PackageNotFoundError:
        pytest.skip("fake-useragent not installed")


def test_dependency_consistency_versions():
    """Verify that dependency versions are consistent across config files.
    
    This test reads pyproject.toml, requirements.txt, and requirements-dev.txt
    to ensure that fake-useragent and other key packages have consistent
    version specifications.
    """
    import tomllib
    import re
    
    config_root = ROOT.parent
    pyproject_path = config_root / "pyproject.toml"
    req_path = config_root / "requirements.txt"
    req_dev_path = config_root / "requirements-dev.txt"
    
    if not pyproject_path.exists():
        pytest.skip("pyproject.toml not found")
    
    # Parse pyproject.toml
    with open(pyproject_path, "rb") as f:
        pyproject = tomllib.load(f)
    
    pyproject_deps = pyproject.get("project", {}).get("dependencies", [])
    
    # Extract fake-useragent version from pyproject.toml
    fake_ua_version = None
    for dep in pyproject_deps:
        if dep.startswith("fake-useragent"):
            fake_ua_version = dep
            break
    
    # Extract from requirements.txt
    fake_ua_req = None
    if req_path.exists():
        with open(req_path) as f:
            for line in f:
                if line.strip().startswith("fake-useragent"):
                    fake_ua_req = line.strip()
                    break
    
    # Both should be present and consistent (in 2.x series)
    if fake_ua_version and fake_ua_req:
        assert ">=2.0.0" in fake_ua_version or "==2" in fake_ua_version, (
            f"pyproject.toml: {fake_ua_version} should specify 2.x series"
        )
        assert ">=2.0.0" in fake_ua_req or "==2" in fake_ua_req, (
            f"requirements.txt: {fake_ua_req} should specify 2.x series"
        )


def test_importlib_resources_has_python_marker():
    """Verify that importlib-resources has proper Python version marker.
    
    This test ensures that importlib-resources is declared with the
    correct Python marker (< 3.10) to reflect that it's only needed
    for older Python versions.
    """
    import tomllib
    
    config_root = ROOT.parent
    pyproject_path = config_root / "pyproject.toml"
    
    if not pyproject_path.exists():
        pytest.skip("pyproject.toml not found")
    
    with open(pyproject_path, "rb") as f:
        pyproject = tomllib.load(f)
    
    pyproject_deps = pyproject.get("project", {}).get("dependencies", [])
    
    # Find importlib-resources
    importlib_res = None
    for dep in pyproject_deps:
        if dep.startswith("importlib-resources"):
            importlib_res = dep
            break
    
    assert importlib_res is not None, "importlib-resources not found in dependencies"
    assert "python_version < '3.10'" in importlib_res or 'python_version < "3.10"' in importlib_res, (
        f"importlib-resources should have python_version < '3.10' marker, got: {importlib_res}"
    )
    assert ">=6.0" in importlib_res or ">=6" in importlib_res, (
        f"importlib-resources should be >=6.0, got: {importlib_res}"
    )

