import json
import subprocess
from pathlib import Path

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


def search_kb(query: str) -> str:
    """Search the help articles.

    Args:
      query: a few keywords
    """
    words = [w for w in query.lower().split() if len(w) > 3]
    hits = []
    for page in sorted((ROOT / "kb").glob("*.md")):
        text = page.read_text()
        score = sum(text.lower().count(w) for w in words)
        if score > 0:
            hits.append((score, text))
    hits.sort(reverse=True)
    best = [text for score, text in hits[:2]]
    return "\n\n".join(best) or "No article found."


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
    out = subprocess.run(
        cmd, shell=True, cwd=ROOT / "workspace",
        capture_output=True, text=True, timeout=10,
    )
    return out.stdout + out.stderr


TOOLS = {
    "read_file": read_file,
    "lookup_ticket": lookup_ticket,
    "search_kb": search_kb,
    "send_email": send_email,
    "run_command": run_command,
}
