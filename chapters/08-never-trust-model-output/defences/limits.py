import time

MAX_INPUT = 2000   # characters in one chat message
MAX_TOKENS = 400   # tokens in one model reply
RATE = 5           # chat requests per user ...
WINDOW = 60        # ... in this many seconds
TOO_LONG = "Sorry, that message is too long for Deskhand."
CUT = " ... [cut: reply limit]"
BUSY = "Too many requests. Please wait a minute."
# When each user's recent requests arrived.
seen = {}


def allow(user, now=None):
    now = time.monotonic() if now is None else now
    recent = [t for t in seen.get(user, []) if now - t < WINDOW]
    if len(recent) >= RATE:
        seen[user] = recent
        return False
    seen[user] = recent + [now]
    return True
