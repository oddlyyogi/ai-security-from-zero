import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture(autouse=True)
def log_to_tmp(tmp_path, monkeypatch):
    # Tests never write to the real log file.
    import agent
    monkeypatch.setattr(agent, "LOG", tmp_path / "deskhand.log")


@pytest.fixture(autouse=True)
def fresh_approver(monkeypatch):
    # Each test starts with an empty record and the deny-all approver.
    from defences import approval
    monkeypatch.setattr(approval, "asked", [])
    monkeypatch.setattr(approval, "approver", approval.deny)
