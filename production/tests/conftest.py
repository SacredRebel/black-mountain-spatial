import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("BMPROD_HOME", str(tmp_path / "home"))
    return tmp_path / "home"


def bpy_available():
    try:
        import importlib.util
        return importlib.util.find_spec("bpy") is not None
    except Exception:
        return False
