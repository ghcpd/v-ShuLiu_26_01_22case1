# Dependency Upgrade Case Study: fake-useragent 2.x

This is a minimal Python project demonstrating a realistic dependency upgrade scenario based on the `fake-useragent` conda-forge feedstock PR #20 and upstream issue #429.

## Overview

The project showcases how to:
- Upgrade and align dependency versions across multiple configuration files
- Add conditional dependencies for specific Python versions
- Unify the minimum supported Python version
- Ensure consistency between `pyproject.toml`, `requirements.txt`, and CI configuration

### Key Changes Made

1. **Upgraded `fake-useragent`** from 1.x to 2.x series across all configs
2. **Updated `importlib-resources`** to >=6.0 with proper Python version marker (`python_version < "3.10"`)
3. **Reorganized dependencies** by moving test tools to dev-only scope
4. **Set minimum Python version** to 3.9 to match real feedstock PR intent
5. **Created/validated CI workflow** to respect minimum Python version constraints
6. **Enhanced `auto_test.py`** to perform automated consistency checks

## Project Structure

```
.
├── src/
│   └── app.py                    # Main application code
├── tests/
│   └── test_app.py               # Test suite with dependency upgrade tests
├── .github/
│   └── workflows/
│       └── ci.yml                # GitHub Actions CI workflow
├── pyproject.toml                # Project metadata and dependencies
├── requirements.txt              # Runtime dependencies
├── requirements-dev.txt          # Development dependencies
├── auto_test.py                  # Enhanced test automation script
├── report.json                   # Dependency upgrade summary
└── README.md                     # This file
```

## Dependency Configuration

### Runtime Dependencies (requirements.txt & pyproject.toml)

- `fake-useragent>=2.0.0` - Updated to 2.x series
- `importlib-resources>=6.0; python_version < "3.10"` - Conditional for Python < 3.10

### Development Dependencies (requirements-dev.txt & pyproject.toml[dev])

- `pytest>=7.0` - Test runner
- `pytest-cov>=4.0` - Code coverage reporting

### Minimum Python Version

- **Before**: Python 3.8+
- **After**: Python 3.9+

This aligns with the real feedstock PR and ensures consistency with conditional dependency markers.

## Setup and Usage

### 1. Setting Up the Environment

#### Option A: Using `auto_test.py` (Recommended)

This is the quickest way to set up everything and run all checks:

```powershell
python auto_test.py
```

This will:
1. Create a virtual environment in `.venv/`
2. Install all dependencies
3. Run dependency consistency checks
4. Execute all tests
5. Generate detailed logs in `logs/test_run.log`

#### Option B: Manual Setup

```powershell
# Create virtual environment
python -m venv .venv

# Activate virtual environment
.venv\Scripts\activate  # On Windows
# or
source .venv/bin/activate  # On macOS/Linux

# Install runtime dependencies
pip install -r requirements.txt

# Install development dependencies
pip install -r requirements-dev.txt
```

### 2. Running Tests

#### Using pytest directly

```powershell
# Run all tests
pytest -v

# Run specific test file
pytest tests/test_app.py -v

# Run specific test
pytest tests/test_app.py::test_fake_useragent_version_is_2x -v

# Run with coverage
pytest --cov=src tests/
```

#### Using auto_test.py

```powershell
python auto_test.py
```

This runs tests plus additional consistency checks.

### 3. Interpreting the Output

#### auto_test.py Console Output

When you run `auto_test.py`, you'll see color-coded output in the console:

- **Green (✓)**: Checks passed or tests successful
- **Red (✗)**: Checks failed or tests failed
- **Yellow (⚠)**: Warnings (non-fatal issues)

Example output:
```
======================================================================
VERSION CONSISTENCY CHECK
======================================================================

fake-useragent: ✓ PASS (consistent: >=2.0.0)
  pyproject.toml (main): >=2.0.0
  requirements.txt: >=2.0.0
  requirements-dev.txt: >=2.0.0

importlib-resources: ✓ PASS (consistent: >=6.0; python_version < '3.10')
  pyproject.toml (main): >=6.0; python_version < '3.10'
  requirements.txt: >=6.0; python_version < "3.10"
```

#### Log File

All detailed output is written to `logs/test_run.log` including:
- All command output
- Consistency check results
- Test results
- Final status line: `TEST RESULT: PASSED` or `TEST RESULT: FAILED`

### 4. Key Test Cases

The test suite includes several tests that validate the dependency upgrade:

#### `test_fake_useragent_version_is_2x()`
Verifies that fake-useragent is installed and in the 2.x series. This test:
- **Fails** with the original configuration (1.4.0)
- **Passes** after upgrade to 2.x

#### `test_dependency_consistency_versions()`
Checks that fake-useragent version specifications are consistent across:
- `pyproject.toml`
- `requirements.txt`
- All references should be to 2.x series

#### `test_importlib_resources_has_python_marker()`
Validates that importlib-resources:
- Is declared with `python_version < "3.10"` marker
- Has minimum version `>=6.0`

## Dependency Upgrade Details

### Issues Identified and Resolved

See `report.json` for complete details. Key issues:

| Package | Original | Updated | Reason |
|---------|----------|---------|--------|
| fake-useragent | 1.4.0 (runtime) vs 2.0.0 (dev) | >=2.0.0 | Unified to 2.x series across all configs |
| importlib-resources | >=5.0 (no marker) | >=6.0; python_version < "3.10" | Added Python marker, updated version |
| pytest | In runtime requirements | Moved to dev only | Test tools should not be runtime deps |
| python_requires | >=3.8 | >=3.9 | Aligned with feedstock PR intent |

### Files Modified

1. **pyproject.toml**
   - Updated `requires-python` to `>=3.9`
   - Upgraded `fake-useragent` to `>=2.0.0`
   - Updated `importlib-resources` with Python marker
   - Cleaned up dev dependencies

2. **requirements.txt**
   - Upgraded `fake-useragent` to `>=2.0.0`
   - Updated `importlib-resources` version to `>=6.0`
   - Removed `pytest` (dev dependency)

3. **requirements-dev.txt**
   - Changed from `-f requirements.txt` to `-r requirements.txt`
   - Aligned versions with pyproject.toml
   - Added `pytest` and `pytest-cov`

4. **.github/workflows/ci.yml** (Created)
   - Set Python matrix to `["3.9", "3.10", "3.11"]`
   - Respects minimum Python version from pyproject.toml
   - Installs dependencies from requirements files

5. **auto_test.py** (Enhanced)
   - Added version consistency checking
   - Added unused dependency detection
   - Added CI matrix compatibility checking
   - ANSI color output for better readability

6. **tests/test_app.py** (Enhanced)
   - Added `test_fake_useragent_version_is_2x()` to verify 2.x upgrade
   - Added `test_dependency_consistency_versions()` for cross-file consistency
   - Added `test_importlib_resources_has_python_marker()` for conditional deps

## Consistency Checks Performed

### 1. Version Consistency Check
Verifies that each key package (fake-useragent, importlib-resources, pytest, pytest-cov) has consistent version specifications across:
- pyproject.toml (main dependencies)
- pyproject.toml (dev dependencies)
- requirements.txt
- requirements-dev.txt

### 2. Unused Dependencies Check
Identifies potentially unused dependencies by:
- Analyzing imports in `src/` and `tests/` directories
- Comparing against declared dependencies
- Allowing for known utilities (pytest, setuptools, etc.)

### 3. CI Matrix Compatibility Check
Ensures that:
- CI matrix Python versions don't go below the declared minimum in pyproject.toml
- Example: If pyproject.toml requires Python 3.9+, CI shouldn't test on 3.8

## Common Issues and Troubleshooting

### Issue: "ImportError: No module named 'fake_useragent'"
**Solution**: Run `python auto_test.py` or manually install dev dependencies:
```powershell
pip install -r requirements-dev.txt
```

### Issue: "TEST RESULT: FAILED" - Version inconsistency detected
**Solution**: Run each test individually to see which check failed:
```powershell
pytest tests/test_app.py::test_dependency_consistency_versions -v
```

### Issue: Virtual environment not created
**Solution**: Manually create it:
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
```

## Development Workflow

1. Make changes to dependencies
2. Update all three config files consistently:
   - `pyproject.toml`
   - `requirements.txt`
   - `requirements-dev.txt`
3. Run `python auto_test.py` to validate
4. Fix any consistency issues reported
5. Commit changes with detailed messages

## CI/CD Integration

The `.github/workflows/ci.yml` workflow:
- Runs on push to `main` and `develop` branches
- Tests on Python 3.9, 3.10, and 3.11 (aligned with minimum supported version)
- Installs and validates dependencies
- Runs full test suite with pytest

## References

- **Real PR**: `fake-useragent` conda-forge feedstock PR #20
- **Real Issue**: `fake-useragent` upstream issue #429
- **Upgrade Target**: Moving from 1.x to 2.x series with improved dependency management

## Notes

- The function `get_user_agent_source()` in `src/app.py` maintains stable behavior across upgrades
- Tests use `pytest.importorskip("fake_useragent")` for graceful handling when optional dependencies aren't installed
- All changes maintain backward compatibility at the public API level
