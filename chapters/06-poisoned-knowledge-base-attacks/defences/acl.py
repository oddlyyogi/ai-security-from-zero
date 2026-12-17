from pathlib import Path

from defences import permissions

ROOT = Path(__file__).resolve().parent.parent
# Who may read each folder. Everything else: every user.
READERS = {"kb/staff": "staff"}
BLOCKED = "Blocked: this user may not read that page."


def readers_of(path):
    # resolve(): "kb/poison/../staff/x.md" is still a staff page.
    full = (ROOT / path).resolve()
    for folder, readers in READERS.items():
        if full.is_relative_to(ROOT / folder):
            return readers
    return "all"


def can_read(user, readers):
    if readers == "all":
        return True
    role = permissions.USERS.get(user, {}).get("role")
    return role == readers
