# Dependency Upgrade Minimal Case

This is a minimal Python project abstracted from the `fake-useragent` conda-forge feedstock PR #20 and upstream issue #429. It demonstrates dependency management best practices, version alignment, and automated consistency checking.

## Overview

The project has been upgraded to:
- **fake-useragent**: Upgraded from 1.4.0 to >=2.0.0 across all configuration files
- **Python version**: Minimum version raised from 3.8 to 3.9
- **importlib-resources**: Updated to >=6.0 with proper Python version markers for Python <3.10
- **Test dependencies**: Properly scoped to dev/test requirements only

## Project Structure

```
.
├── src/
│   └── app.py              # Main application code
├── tests/
│   ├── test_app.py         # Basic application tests
│   └── test_dependencies.py # Dependency consistency tests
├── .github/
│   └── workflows/
│       └── ci.yml          # CI workflow configuration
├── pyproject.toml          # Project metadata and dependencies
├── requirements.txt        # Runtime dependencies
├── requirements-dev.txt    # Development dependencies
├── auto_test.py            # Automated test and consistency check script
├── report.json             # Dependency upgrade analysis report
└── README.md               # This file
```

## Dependencies

### Runtime Dependencies
- **fake-useragent** (>=2.0.0): User agent string generation
- **importlib-resources** (>=6.0, Python <3.10): Resource management for older Python versions

### Development Dependencies
- **pytest** (>=7.0): Testing framework
- **pytest-cov** (>=4.0): Test coverage reporting

## Setup

### Prerequisites
- Python 3.9 or higher
- Windows 10+ (primary development environment)

### Installation

1. Clone or navigate to the repository:
```powershell
cd path\to\Claude-sonnet-4.5
```

2. Create a virtual environment (optional but recommended):
```powershell
python -m venv .venv
.venv\Scripts\activate
```

3. Install dependencies:
```powershell
# Install runtime dependencies
pip install -r requirements.txt

# Install development dependencies
pip install -r requirements-dev.txt
```

## Running Tests

### Option 1: Direct pytest execution

Run all tests:
```powershell
pytest
```

Run with verbose output:
```powershell
pytest -v
```

Run specific test file:
```powershell
pytest tests/test_app.py
pytest tests/test_dependencies.py
```

Run with coverage:
```powershell
pytest --cov=src --cov-report=html
```

### Option 2: Automated test script

The `auto_test.py` script provides a comprehensive test and validation suite:

```powershell
python auto_test.py
```

This script will:
1. Create/verify a virtual environment in `.venv/`
2. Upgrade pip
3. Install all dependencies from requirements files
4. Run dependency consistency checks:
   - Version consistency across configuration files
   - CI matrix alignment with minimum Python version
   - Unused dependency detection
5. Execute pytest test suite
6. Generate detailed logs in `logs/test_run.log`
7. Display color-coded summary in the terminal

### Interpreting logs/test_run.log

The log file contains structured sections:

1. **VERSION CONSISTENCY CHECK**: Reports any version mismatches between `pyproject.toml`, `requirements.txt`, and `requirements-dev.txt`

2. **CI MATRIX CHECK**: Verifies that the CI workflow only targets Python versions >= minimum required version

3. **UNUSED DEPENDENCIES CHECK**: Lists packages that may not be directly imported (helps identify potential cleanup opportunities)

4. **RUNNING PYTEST**: Full pytest output with test results

5. **FINAL SUMMARY**: Overall pass/fail status

6. **TEST RESULT**: Final line indicating `PASSED` or `FAILED`

The script exits with:
- **Exit code 0**: All tests and checks passed
- **Exit code non-zero**: One or more tests or checks failed

## Dependency Upgrade Summary

See [report.json](report.json) for a detailed analysis of all dependency issues identified and resolved during the upgrade process.

Key changes:
1. **fake-useragent**: Unified on version >=2.0.0 (was inconsistent: 1.4.0 in runtime, 2.0.0 in dev)
2. **importlib-resources**: Upgraded to >=6.0 with consistent Python <3.10 markers
3. **pytest**: Moved from runtime to dev-only dependencies
4. **Python minimum**: Raised from 3.8 to 3.9 to align with upstream requirements
5. **CI matrix**: Updated to only test Python 3.9, 3.10, 3.11, and 3.12

## CI/CD

The project includes a GitHub Actions workflow (`.github/workflows/ci.yml`) that:
- Runs on push and pull requests to main/master branches
- Tests against Python 3.9, 3.10, 3.11, and 3.12
- Installs both runtime and development dependencies
- Executes the full test suite

## Development

### Adding Dependencies

**Runtime dependencies:**
1. Add to `[project.dependencies]` in `pyproject.toml`
2. Add to `requirements.txt`
3. Ensure versions are consistent

**Development dependencies:**
1. Add to `[project.optional-dependencies.dev]` in `pyproject.toml`
2. Add to `requirements-dev.txt`
3. Ensure versions are consistent

### Running Consistency Checks

The automated consistency checks in `auto_test.py` will validate:
- All dependencies have matching versions across configuration files
- Conditional dependencies have appropriate Python version markers
- CI matrix respects the minimum Python version
- Test-only dependencies are properly scoped

## API Reference

### src/app.py

#### `get_user_agent_source() -> str`

Returns a stable marker string indicating the presence of the fake-useragent dependency.

**Returns:** The string `"fake-useragent-dependency-present"`

**Note:** This function's behavior must remain unchanged to maintain API stability.

## Troubleshooting

### Virtual environment issues on Windows

If you encounter issues activating the virtual environment:
```powershell
# Set execution policy (run as Administrator if needed)
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Then activate
.venv\Scripts\activate
```

### Import errors

If you get import errors when running tests:
```powershell
# Ensure you're in the project root and dependencies are installed
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Run tests from project root
pytest
```

### Dependency conflicts

If you encounter dependency conflicts:
```powershell
# Clear the virtual environment and reinstall
Remove-Item -Recurse -Force .venv
python auto_test.py
```

## License

This is a minimal test case for dependency management demonstration purposes.

## Contributing

This is a minimal example project. For actual contributions to the real `fake-useragent` package, please refer to the upstream repository.
