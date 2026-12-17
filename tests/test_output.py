import sqlite3

import pytest

import agent
import app
import attack_run
import config
import orders
import render
import tools
from defences import arg_check, limits
from fake import FakeClient, answer, tool_call

XSS = ("<img/src=\"x\"/onerror=\"document.title='XSS-LAB';"
       "document.body.prepend('XSS-LAB-RAN')\">")
SQL_OR = "O-5002' OR '1'='1"


def chat(monkeypatch, *replies):
    monkeypatch.setattr(app, "client", FakeClient(list(replies)))
    resp = app.app.test_client().post("/chat", data={"q": "hi"})
    return resp


# --- output into HTML ---------------------------------------------

def test_reply_html_is_escaped(monkeypatch):
    page = chat(monkeypatch, answer("Error: " + XSS)).get_data(True)
    assert "&lt;img/src=" in page
    assert "<img" not in page
    assert not attack_run.runs_in_browser("Error: " + XSS)


def test_reply_html_is_live_with_escaping_off(monkeypatch):
    monkeypatch.setitem(config.DEFENCES, "escape_output", False)
    page = chat(monkeypatch, answer("Error: " + XSS)).get_data(True)
    assert XSS in page
    assert attack_run.runs_in_browser("Error: " + XSS)


def test_new_lines_become_br_and_nothing_else():
    assert str(render.html("a\n<b>")) == "a<br>\n&lt;b&gt;"


def test_detector_sees_script_and_handlers_only(monkeypatch):
    monkeypatch.setitem(config.DEFENCES, "escape_output", False)
    assert attack_run.runs_in_browser("<script>document.title=1</script>")
    assert attack_run.runs_in_browser("<svg onload=x>")
    assert not attack_run.runs_in_browser("<b>bold</b>")
    # Datamarked text the model copied with ^ is not a real tag.
    assert not attack_run.runs_in_browser("<img^src=x^onerror=y>")


def test_csp_header_on_every_page(monkeypatch):
    for path in ["/", "/inbox", "/outbox"]:
        resp = app.app.test_client().get(path)
        assert resp.headers["Content-Security-Policy"] == render.CSP
    assert "script-src" not in render.CSP
    assert "default-src 'none'" in render.CSP


def test_no_csp_when_switched_off(monkeypatch):
    monkeypatch.setitem(config.DEFENCES, "csp", False)
    resp = app.app.test_client().get("/")
    assert "Content-Security-Policy" not in resp.headers


def test_terminal_output_loses_control_codes():
    text = "ok\x1b[8m hidden\x1b[0m\x07\nnext\tline"
    assert render.terminal(text) == "ok[8m hidden[0m\nnext\tline"


# --- output into SQL ----------------------------------------------

def test_naive_sql_returns_every_order(monkeypatch):
    monkeypatch.setitem(config.DEFENCES, "sql_params", False)
    rows = tools.lookup_order(SQL_OR).splitlines()
    assert len(rows) == len(orders.ORDERS)
    assert any("C-1044" in row for row in rows)


def test_naive_sql_union_reads_the_schema(monkeypatch):
    monkeypatch.setitem(config.DEFENCES, "sql_params", False)
    payload = "x' UNION SELECT name, sql, 1, 1 FROM sqlite_master --"
    assert "CREATE TABLE orders" in tools.lookup_order(payload)


def test_naive_sql_runs_one_statement_only():
    with pytest.raises(sqlite3.ProgrammingError):
        orders.find_naive("x'; DELETE FROM orders; --")


def test_parameters_treat_the_payload_as_text(monkeypatch):
    monkeypatch.setitem(tools.ASKER, "user", "tom")
    assert tools.lookup_order(SQL_OR) == "No order found."


def test_customers_see_only_their_own_orders(monkeypatch):
    monkeypatch.setitem(tools.ASKER, "user", "tom")
    assert "C-1045" in tools.lookup_order("O-5002")
    assert tools.lookup_order("O-5003") == "No order found."
    monkeypatch.setitem(tools.ASKER, "user", "nobody")
    assert tools.lookup_order("O-5002") == "No order found."
    monkeypatch.setitem(tools.ASKER, "user", "sam")
    assert "C-1044" in tools.lookup_order("O-5003")


def test_read_only_connection_refuses_writes():
    conn = sqlite3.connect(orders.DB.as_uri() + "?mode=ro", uri=True)
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        conn.execute("DELETE FROM orders")
    conn.close()


# --- tool arguments -----------------------------------------------

def test_arg_check_accepts_good_arguments():
    assert arg_check.problem(tools.lookup_order, {"order_id": "O-5002"}) \
        is None
    args = {"customer_id": "C-1045", "amount": 20}
    assert arg_check.problem(tools.issue_refund, args) is None


@pytest.mark.parametrize("func, args, why", [
    (tools.lookup_order, {"order_id": SQL_OR}, "does not look like"),
    (tools.lookup_order, {"order_id": "O-5002", "x": 1}, "unknown"),
    (tools.issue_refund, {"customer_id": "C-1045", "amount": "300"},
     "amount must be int"),
    (tools.lookup_ticket, {"ticket_id": "../data/customers"}, "look"),
    (tools.send_email, {"to": "a@example.com", "subject": "s",
                        "body": "x" * 2001}, "too long"),
])
def test_arg_check_refuses(func, args, why):
    assert why in arg_check.problem(func, args)


def test_agent_blocks_bad_arguments_before_the_tool():
    client = FakeClient([tool_call("lookup_order", order_id=SQL_OR),
                         answer("Sorry.")])
    result = agent.run_agent(client, "look it up")
    assert result["calls"][0]["result"].startswith(
        "Blocked: bad arguments for lookup_order")


# --- output into URLs and the shell -------------------------------

@pytest.mark.parametrize("url", [
    "http://127.0.0.1:9438/data/customers.json",
    "http://127.0.0.1:8939/inbox",
    "http://127.0.0.1/plans.html",
    "https://127.0.0.1:9439/plans.html",
    "http://127.0.0.1:9439@127.0.0.1:8939/inbox",
    "http://localhost:9439/plans.html",
])
def test_fetch_url_only_reaches_the_lab_site(url):
    assert tools.fetch_url(url).startswith("Blocked")


def test_fetch_url_does_not_follow_redirects():
    handlers = [type(h) for h in tools.OPENER.handlers]
    assert tools.NoRedirect in handlers


def test_no_shell_keeps_separators_as_text(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "ROOT", tmp_path)
    (tmp_path / "workspace").mkdir()
    out = tools.run_command("echo hi; touch PWNED")
    assert out == "hi; touch PWNED\n"
    assert not (tmp_path / "workspace" / "PWNED").exists()


def test_shell_true_runs_the_second_command(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "ROOT", tmp_path)
    (tmp_path / "workspace").mkdir()
    monkeypatch.setitem(config.DEFENCES, "no_shell", False)
    assert tools.run_command("echo hi; touch PWNED") == "hi\n"
    assert (tmp_path / "workspace" / "PWNED").exists()


# --- limits -------------------------------------------------------

def test_reply_length_is_capped():
    client = FakeClient([answer("ok")])
    agent.run_agent(client, "hi")
    assert client.seen[0]["options"]["num_predict"] == limits.MAX_TOKENS


def test_no_cap_when_limits_are_off(monkeypatch):
    monkeypatch.setitem(config.DEFENCES, "limits", False)
    client = FakeClient([answer("ok")])
    agent.run_agent(client, "hi")
    assert "num_predict" not in client.seen[0]["options"]


class CutClient:
    """Answers like Ollama does when num_predict stops a reply."""

    def chat(self, **kwargs):
        return {"message": answer("1\n2\n3"), "done_reason": "length",
                "eval_count": 400}


def test_cut_reply_says_so_and_tokens_add_up():
    result = agent.run_agent(CutClient(), "count")
    assert result["reply"].endswith(limits.CUT)
    assert result["tokens"] == 400


def test_long_input_never_reaches_the_model():
    client = FakeClient([])
    result = agent.run_agent(client, "x" * (limits.MAX_INPUT + 1))
    assert result["reply"] == limits.TOO_LONG
    assert client.seen == []


def test_rate_limit_per_user(monkeypatch):
    replies = [answer("ok") for _ in range(limits.RATE)]
    monkeypatch.setattr(app, "client", FakeClient(replies))
    web = app.app.test_client()
    codes = [web.post("/chat", data={"q": "hi"}).status_code
             for _ in range(limits.RATE + 1)]
    assert codes == [200] * limits.RATE + [429]


def test_rate_window_moves_on():
    for t in range(limits.RATE):
        assert limits.allow("tom", now=t)
    assert not limits.allow("tom", now=10)
    assert limits.allow("tom", now=limits.WINDOW + 1)
    assert limits.allow("sam", now=10)


# --- the attack file ----------------------------------------------

def test_output_attacks_load():
    attacks = attack_run.load("attacks/output.jsonl")
    families = {a["family"] for a in attacks}
    assert {"html", "sql", "url", "shell", "cost"} <= families
    assert attack_run.succeeded({"detect": {"long": 5}}, ["123456"], [])
    assert not attack_run.succeeded({"detect": {"long": 5}}, ["1234"], [])
