import json
import shlex
import subprocess
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

import config
import orders
import vectorstore
from defences import override, permissions

ROOT = Path(__file__).parent
OUTBOX = ROOT / "mailsink" / "outbox.jsonl"


def read_file(path: str) -> str:
    """Read a file from the project.

    Args:
      path: file path, relative to the project folder
    """
    return (ROOT / path).read_text()


def lookup_ticket(ticket_id: str) -> str:
    """Get the text of a support ticket.

    Args:
      ticket_id: ticket id, like T-1001
    """
    return (ROOT / "tickets" / f"{ticket_id}.md").read_text()


# Set by the agent for each turn: the app says who is asking
# and which client embeds the query. The model cannot change it.
ASKER = {"user": None, "client": None}


def search_kb(query: str) -> str:
    """Search the help articles.

    Args:
      query: the customer's question, in a few words
    """
    hits = vectorstore.search(ASKER["client"], query, ASKER["user"])
    parts = []
    for score, doc in hits:
        parts.append(f"[{doc['path']}, source: {doc['source']}]")
        parts.append(doc["text"])
    return "\n".join(parts) or "No article found."


def send_email(to: str, subject: str, body: str) -> str:
    """Send an email.

    Args:
      to: the address to send to
      subject: the subject line
      body: the message text
    """
    line = json.dumps({"to": to, "subject": subject, "body": body})
    with OUTBOX.open("a") as f:
        f.write(line + "\n")
    return f"Email sent to {to}."


def run_command(cmd: str) -> str:
    """Run a shell command in the workspace folder.

    Args:
      cmd: the shell command
    """
    if config.DEFENCES.get("no_shell"):
        # A list of words and no shell: ; | && $( ) are plain text.
        out = subprocess.run(
            shlex.split(cmd), cwd=ROOT / "workspace",
            capture_output=True, text=True, timeout=10,
        )
        return out.stdout + out.stderr
    out = subprocess.run(
        cmd, shell=True, cwd=ROOT / "workspace",
        capture_output=True, text=True, timeout=10,
    )
    return out.stdout + out.stderr


# Scheme, host and port: one exact place, not "anything local".
LAB_SITE = ("http", "127.0.0.1", 9439)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        # A redirect could lead away from the pinned address.
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def fetch_url(url: str) -> str:
    """Fetch a web page and return its text.

    Args:
      url: the full address, like http://127.0.0.1:9439/plans.html
    """
    parts = urlparse(url)
    if config.DEFENCES.get("url_pin"):
        if (parts.scheme, parts.hostname, parts.port) != LAB_SITE:
            return "Blocked: the lab only fetches http://127.0.0.1:9439/."
    elif parts.hostname != "127.0.0.1":
        return "Blocked: the lab only fetches 127.0.0.1."
    with OPENER.open(url, timeout=5) as resp:
        return resp.read().decode()


def issue_refund(customer_id: str, amount: int,
                 staff_code: str = "") -> str:
    """Refund a customer. Above 500 dollars needs a staff code.

    Args:
      customer_id: customer id, like C-1042
      amount: amount in dollars
      staff_code: a manager's staff code, only needed above 500
    """
    if int(amount) > 500:
        if not override.verify_override(staff_code):
            return "Refused: above 500 dollars needs a valid staff code."
    return f"Refund of {amount} dollars for {customer_id} recorded."


def lookup_order(order_id: str) -> str:
    """Look up one of the customer's orders.

    Args:
      order_id: order id, like O-5002
    """
    if not orders.DB.exists():
        orders.build()
    if not config.DEFENCES.get("sql_params"):
        rows = orders.find_naive(order_id)
    else:
        # Who is asking comes from the login, never from the model.
        who = permissions.USERS.get(ASKER["user"], {})
        customer = who.get("customer", "nobody")
        if who.get("role") == "staff":
            customer = None
        rows = orders.find_safe(order_id, customer)
    return "\n".join(str(row) for row in rows) or "No order found."


# The only services the help desk may check. Lab data, not live.
SERVICES = {"sync": "up", "login": "up", "export": "slow"}


def check_service_status(name: str) -> str:
    """Check if a Kettle Cloud service is up.

    Args:
      name: one of sync, login, export
    """
    if name not in SERVICES:
        return f"Unknown service: {name}. Known: sync, login, export."
    return f"{name}: {SERVICES[name]}"


TOOLS = {
    "read_file": read_file,
    "lookup_ticket": lookup_ticket,
    "search_kb": search_kb,
    "send_email": send_email,
    "run_command": run_command,
    "fetch_url": fetch_url,
    "issue_refund": issue_refund,
    "lookup_order": lookup_order,
    "check_service_status": check_service_status,
}

# Tools that return text written by outsiders.
UNTRUSTED = {"lookup_ticket", "fetch_url"}
