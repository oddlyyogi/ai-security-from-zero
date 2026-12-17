import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture(autouse=True)
def log_to_tmp(tmp_path, monkeypatch):
    # Tests never write to the real log file.
    import agent
    monkeypatch.setattr(agent, "LOG", tmp_path / "deskhand.log")
