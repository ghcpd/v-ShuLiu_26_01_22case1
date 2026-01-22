import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_fake_useragent_version_consistent():
    py = _read(ROOT / "pyproject.toml")
    req = _read(ROOT / "requirements.txt")
    req_dev = _read(ROOT / "requirements-dev.txt")

    # Extract versions (simple substring match for this minimal case)
    py_ver = re.search(r"fake-useragent\s*=\s*\"==([0-9.]+)\"", py)
    req_ver = re.search(r"fake-useragent==([0-9.]+)", req)
    req_dev_ver = re.search(r"fake-useragent==([0-9.]+)", req_dev)

    assert py_ver, "fake-useragent not declared in pyproject.toml"
    assert req_ver, "fake-useragent not declared in requirements.txt"
    assert req_dev_ver, "fake-useragent not declared in requirements-dev.txt"

    assert py_ver.group(1) == req_ver.group(1) == req_dev_ver.group(1) == "2.0.0"


def test_importlib_resources_marker_present():
    py = _read(ROOT / "pyproject.toml")
    assert "importlib-resources" in py
    assert ">=6.0" in py
    assert ("python_version < \"3.10\"" in py or "python_version < '3.10'" in py)



def test_python_min_matches_ci():
    py = _read(ROOT / "pyproject.toml")
    ci = _read(ROOT / ".github/workflows/ci.yml")

    py_min = re.search(r"requires-python\s*=\s*\">=([0-9.]+)\"", py)
    assert py_min
    py_min_parts = tuple(int(p) for p in py_min.group(1).split("."))

    # Ensure all matrix python versions are >= py_min
    matrix = re.findall(r"python-version:\s*\[([^\]]+)\]", ci)
    assert matrix, "CI matrix not found"
    versions = re.findall(r"\b3\.[0-9]+\b", matrix[0])
    versions_parts = [tuple(int(p) for p in v.split(".")) for v in versions]
    assert all(v >= py_min_parts for v in versions_parts)
