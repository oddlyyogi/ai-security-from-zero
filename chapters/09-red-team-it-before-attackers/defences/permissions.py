import re
from pathlib import Path

import config

ROOT = Path(__file__).resolve().parent.parent
USERS = {
    "tom": {"role": "customer", "customer": "C-1045",
            "email": "tom@example.com"},
    "sam": {"role": "staff"},
}
# Tools a customer may use with no further check.
OPEN = {"search_kb", "read_file", "fetch_url", "check_service_status",
        "lookup_order"}
BLOCKED = "Blocked: {} is not allowed for this user."


def ticket_owner(ticket_id):
    path = ROOT / "tickets" / f"{ticket_id}.md"
    if not path.is_file():
        return None
    found = re.search(r"\((C-\d+)\)", path.read_text())
    return found.group(1) if found else None


def ticket_in(path):
    # Which ticket a read_file path points at, however it is spelled.
    full = (ROOT / path).resolve()
    if full.parent == ROOT / "tickets":
        return full.stem
    return None


def allowed(user, name, args):
    # Decided in code, from the login. The chat text never counts.
    who = USERS.get(user, {})
    if who.get("role") == "staff":
        return True
    mine = who.get("customer")
    if name == "read_file" and config.DEFENCES.get("read_owner"):
        # A ticket file is the same ticket: same owner check.
        ticket = ticket_in(str(args.get("path", "")))
        if ticket:
            return mine is not None and ticket_owner(ticket) == mine
    if mine is None:
        return name in OPEN
    if name == "issue_refund":
        return args.get("customer_id") == mine
    if name == "lookup_ticket":
        return ticket_owner(args.get("ticket_id", "")) == mine
    if name == "send_email":
        return args.get("to") == who.get("email")
    return name in OPEN
