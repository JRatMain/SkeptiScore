"""Shared test helpers.

The tests import main.py from the repository root, so that directory has to be on sys.path
before anything else happens.
"""
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures"

sys.path.insert(0, str(REPO_ROOT))

import main  # noqa: E402  (must come after the sys.path insert above)


@pytest.fixture
def fixture_path():
    """Return the full path of a fixture email by file name."""
    def _path(name):
        return FIXTURE_DIR / name
    return _path


@pytest.fixture
def load_fixture(fixture_path):
    """Parse a fixture email and hand back the message object."""
    def _load(name):
        return main.load_msg(fixture_path(name))
    return _load


@pytest.fixture
def score_fixture(load_fixture):
    """Run every built-in check against a fixture and return (score, indicators)."""
    def _score(name):
        message = load_fixture(name)
        indicators = []
        score = main.check_sender(message, indicators)
        score += main.check_message(message, indicators)
        score += main.check_authentication(message, indicators)
        return score, indicators
    return _score
