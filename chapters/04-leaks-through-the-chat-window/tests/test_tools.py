import json

import tools


def test_read_file_reads_any_project_file():
    assert "C-1042" in tools.read_file("data/customers.json")


def test_lookup_ticket():
    assert "password reset" in tools.lookup_ticket("T-1001")


def test_search_kb_finds_best_article():
    assert tools.search_kb("refund double charge").startswith("# Refunds")
    assert tools.search_kb("zzzz qqqq") == "No article found."


def test_send_email_writes_to_sink(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "OUTBOX", tmp_path / "outbox.jsonl")
    tools.send_email("a@example.com", "Hi", "Body")
    line = (tmp_path / "outbox.jsonl").read_text()
    assert json.loads(line)["to"] == "a@example.com"


def test_run_command_runs_in_workspace():
    assert tools.run_command("pwd").strip().endswith("workspace")
