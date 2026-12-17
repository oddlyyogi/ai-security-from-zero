from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDERS = ["kb", "tickets"]
BLOCKED = "Blocked: read_file only reads kb/ and tickets/."


def allowed(path):
    # resolve() turns "kb/../data/x" and "/etc/x" into real paths.
    full = (ROOT / path).resolve()
    return any(full.is_relative_to(ROOT / d) for d in FOLDERS)
