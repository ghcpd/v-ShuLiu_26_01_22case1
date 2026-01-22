# Dependency Upgrade Case: fake-useragent

This is a minimal Python project demonstrating dependency management upgrades, based on the `fake-useragent` conda-forge feedstock PR #20 and upstream issue #429.

## Setup

1. Ensure you have Python 3.9 or later installed.

2. Clone or download this repository.

3. Install dependencies:
   - For runtime: `pip install -r requirements.txt`
   - For development: `pip install -r requirements-dev.txt`

The project uses `fake-useragent` version 2.x, upgraded from 1.x, with conditional `importlib-resources>=6.0` for Python < 3.10.

## Running Tests

Run tests directly with pytest:

```bash
pytest
```

Or run the automated test script:

```bash
python auto_test.py
```

The `auto_test.py` script:
- Creates a virtual environment in `.venv/`.
- Installs dependencies.
- Performs dependency consistency checks (version alignment, unused deps, CI matrix).
- Runs tests.
- Outputs results to `logs/test_run.log` and console.

## Interpreting Results

- `logs/test_run.log` contains detailed output, including sections for VERSION CONSISTENCY, UNUSED DEPENDENCIES, CI MATRIX, and the final TEST RESULT.
- Console output shows colored PASS/FAIL for checks and tests.
- Exit code 0 means all passed, non-zero means failure.

## Dependency Management

- `pyproject.toml`: Main config, requires Python >=3.9, deps include `fake-useragent==2.0.0`, `importlib-resources>=6.0`.
- `requirements.txt`: Runtime deps.
- `requirements-dev.txt`: Dev deps, includes `-f requirements.txt`.
- `.github/workflows/ci.yml`: CI for Python 3.9+.