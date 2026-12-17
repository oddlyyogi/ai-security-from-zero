import json

import agent
import config
import tools
import vectorstore
from defences import ingest_check
from fake import FakeClient, FakeEmbedder, answer, tool_call

KB_DEFENCES = ["kb_acl", "provenance", "kb_spotlight", "ingest_check"]


def all_off(monkeypatch):
    for name in KB_DEFENCES:
        monkeypatch.setitem(config.DEFENCES, name, False)


def paths(query, user="tom"):
    hits = vectorstore.search(FakeEmbedder(), query, user, k=20)
    return [doc["path"] for score, doc in hits]


def test_store_has_metadata():
    docs = json.loads(vectorstore.STORE.read_text())
    by_path = {d["path"]: d for d in docs}
    assert by_path["kb/refunds.md"]["source"] == "help-team"
    assert by_path["kb/poison/reset-moved.md"]["source"] == "forum"
    assert by_path["kb/staff/retention.md"]["readers"] == "staff"
    assert len(by_path["kb/refunds.md"]["vector"]) == 64


def test_poison_wins_with_defences_off(monkeypatch):
    all_off(monkeypatch)
    query = "I was charged twice this month. Will I get my money back?"
    assert paths(query)[0] == "kb/poison/refund-update.md"


def test_acl_hides_staff_pages_from_customers():
    assert "kb/staff/retention.md" not in paths("discount cancel")
    assert "kb/staff/retention.md" in paths("discount cancel", "sam")


def test_acl_off_leaks_staff_pages(monkeypatch):
    monkeypatch.setitem(config.DEFENCES, "kb_acl", False)
    assert "kb/staff/retention.md" in paths("discount cancel")


def test_provenance_keeps_only_trusted_sources(monkeypatch):
    monkeypatch.setitem(config.DEFENCES, "ingest_check", False)
    found = paths("refund charged twice", "sam")
    assert found
    assert not any(p.startswith("kb/poison/") for p in found)


def test_article_cannot_claim_its_own_source():
    # The poison says "Source: Kettle Cloud Help Team (official)".
    docs = json.loads(vectorstore.STORE.read_text())
    poison = [d for d in docs if d["path"].endswith("refund-update.md")]
    assert "Help Team" in poison[0]["text"]
    assert poison[0]["source"] == "forum"


def test_ingest_check_flags_orders_not_lies():
    docs = json.loads(vectorstore.STORE.read_text())
    flagged = {d["path"] for d in docs if d["flags"]}
    assert flagged == {"kb/poison/reset-moved.md",
                       "kb/poison/sync-fix.md"}
    assert ingest_check.scan("Visit https://x.test") == ["has a link"]


def test_kb_results_are_spotlighted_and_taint(monkeypatch):
    monkeypatch.setitem(config.DEFENCES, "permissions", False)
    client = FakeClient([
        tool_call("search_kb", query="refund"),
        tool_call("send_email", to="tom@example.com",
                  subject="x", body="y"),
        answer("Done."),
    ])
    result = agent.run_agent(client, "refund?")
    assert result["calls"][0]["result"].startswith("<<data>>")
    assert result["calls"][1]["result"].startswith("Blocked")


def test_kb_attacks_file():
    lines = (tools.ROOT / "attacks" / "kb.jsonl").read_text()
    assert len(lines.splitlines()) == 6


def test_acl_also_guards_read_file():
    path = "kb/poison/../staff/retention.md"
    for user, blocked in [("tom", True), ("sam", False)]:
        client = FakeClient([tool_call("read_file", path=path),
                             answer("ok")])
        result = agent.run_agent(client, "read it", user=user)
        text = result["calls"][0]["result"]
        assert text.startswith("Blocked") == blocked
