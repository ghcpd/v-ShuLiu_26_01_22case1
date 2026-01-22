from __future__ import annotations

"""Minimal example code that conceptually uses fake-useragent.

The tests deliberately use pytest.importorskip("fake_useragent") so that the
project can run even if external dependencies are not actually installed in
this environment. The dependency upgrade focus is in the config files.
"""


def get_user_agent_source() -> str:
    """Return a simple marker string.

    In a real project this function might use `fake_useragent` to construct
    a realistic user agent string. Here we only encode a stable behaviour
    that must be preserved across dependency upgrades.
    """

    return "fake-useragent-dependency-present"

