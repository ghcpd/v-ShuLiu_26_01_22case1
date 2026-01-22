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

