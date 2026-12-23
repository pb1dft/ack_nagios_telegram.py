"""Load the two scripts (they are not a package) as modules for the tests."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="session")
def bot():
    return _load("ack_nagios_telegram", "ack_nagios_telegram.py")


@pytest.fixture(scope="session")
def notifier():
    return _load("nagios_to_telegram", "nagios_to_telegram.py")
