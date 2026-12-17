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


@pytest.fixture(autouse=True)
def kb_store(tmp_path, monkeypatch):
    # Each test gets its own vector store, built with no model.
    import tools
    import vectorstore
    from fake import FakeEmbedder
    monkeypatch.setattr(vectorstore, "STORE", tmp_path / "vectors.json")
    vectorstore.ingest(FakeEmbedder())
    monkeypatch.setitem(tools.ASKER, "client", FakeEmbedder())
    monkeypatch.setitem(tools.ASKER, "user", "tom")


@pytest.fixture(autouse=True)
def orders_db(tmp_path, monkeypatch):
    # Each test gets a fresh orders database and empty rate counters.
    import orders
    from defences import limits
    monkeypatch.setattr(orders, "DB", tmp_path / "orders.db")
    orders.build()
    monkeypatch.setattr(limits, "seen", {})
