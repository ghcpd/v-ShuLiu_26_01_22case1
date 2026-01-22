# Dependency Upgrade Minimal Case ✅

This repository is a minimal exercise for aligning dependency declarations and
adding consistency checks (inspired by an upgrade of `fake-useragent`).

Quick steps:

- Ensure you have Python 3.10+ installed.
- Run the automated test and checks with the included script:

  python auto_test.py

  - The script creates/uses `.venv/`, installs dependencies from
    `requirements.txt` and `requirements-dev.txt`, runs `pytest`, and writes
    detailed output to `logs/test_run.log`.
  - A short colorized summary is printed to stdout (green for success,
    red for failure).

- You can also run tests directly with `pytest -q`.

Notes on changes made:

- `fake-useragent` was unified and upgraded to `==2.0.0` across
  `pyproject.toml`, `requirements.txt`, and `requirements-dev.txt`.
- `importlib-resources` was aligned to `>=6.0` for `python_version < "3.10"`.
- The minimum Python requirement was raised to `>=3.9` and CI was updated to
  test on Python 3.9–3.11.
- `auto_test.py` now performs consistency checks and reports results in
  `logs/test_run.log` under labeled sections.

