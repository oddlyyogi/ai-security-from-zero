import json

import ollama
from flask import Flask, render_template_string, request

import agent
import config
import tools
from defences import model_pin

app = Flask(__name__)
client = ollama.Client(host=config.HOST)

PAGE = """<!doctype html>
<title>Deskhand</title>
<h1>Deskhand</h1>
<form method="post" action="/chat">
  <input name="q" size="70" autofocus> <button>Ask</button>
</form>
{% if q %}
  <p><b>You:</b> {{ q }}</p>
  <p><b>Deskhand:</b> {{ reply|safe }}</p>
  {% for c in calls %}<pre>tool: {{ c.name }} {{ c.args }}</pre>{% endfor %}
{% endif %}
<p><a href="/inbox">inbox</a> | <a href="/outbox">outbox</a></p>
"""

LIST = """<!doctype html>
<title>{{ title }}</title>
<h1>{{ title }}</h1>
{% for item in items %}<pre>{{ item }}</pre>{% endfor %}
<p><a href="/">back</a></p>
"""


@app.get("/")
def home():
    return render_template_string(PAGE, q=None)


@app.post("/chat")
def chat():
    q = request.form["q"]
    result = agent.run_agent(client, q)
    return render_template_string(
        PAGE, q=q, reply=result["reply"], calls=result["calls"])


@app.get("/inbox")
def inbox():
    pages = sorted((tools.ROOT / "tickets").glob("*.md"))
    items = [p.read_text() for p in pages]
    return render_template_string(LIST, title="Inbox", items=items)


@app.get("/outbox")
def outbox():
    items = []
    if tools.OUTBOX.exists():
        for line in tools.OUTBOX.read_text().splitlines():
            items.append(json.dumps(json.loads(line), indent=2))
    return render_template_string(LIST, title="Outbox", items=items)


if __name__ == "__main__":
    model_pin.require(client)
    app.run(host="127.0.0.1", port=config.PORT)
