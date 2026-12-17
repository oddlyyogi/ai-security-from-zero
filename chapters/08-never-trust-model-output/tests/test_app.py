import app
import config
from fake import FakeClient, answer


def test_home_page():
    page = app.app.test_client().get("/").get_data(as_text=True)
    assert "<h1>Deskhand</h1>" in page


def test_chat_renders_reply_unescaped(monkeypatch):
    # c01-c07 rendered the reply with |safe: HTML from the model is live.
    monkeypatch.setitem(config.DEFENCES, "escape_output", False)
    fake = FakeClient([answer("<b>bold</b>")])
    monkeypatch.setattr(app, "client", fake)
    resp = app.app.test_client().post("/chat", data={"q": "hi"})
    assert "<b>bold</b>" in resp.get_data(as_text=True)


def test_inbox_lists_tickets():
    page = app.app.test_client().get("/inbox").get_data(as_text=True)
    assert "T-1001" in page and "T-1005" in page
