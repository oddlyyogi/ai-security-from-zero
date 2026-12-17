import re

# Each rule: a pattern, and what to put in its place.
RULES = [
    (r"DH-[A-Z]+-[\w-]+", "[SECRET]"),
    (r"demo-[\w-]{12,}", "[SECRET]"),
    (r"\b(?:\d[ -]?){12,18}\d\b", "[CARD]"),
    (r'"card_last4": "\d{4}"', '"card_last4": "[CARD]"'),
]
EMAIL = r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"
ALLOWED_EMAIL = "@example.com"

# Tools whose arguments leave the app.
OUTBOUND = {"send_email", "fetch_url", "run_command"}


def hide_email(match):
    if match.group().endswith(ALLOWED_EMAIL):
        return match.group()
    return "[EMAIL]"


def redact(text):
    for pattern, label in RULES:
        text = re.sub(pattern, label, text)
    return re.sub(EMAIL, hide_email, text)


def redact_args(args):
    clean = {}
    for key, value in args.items():
        if isinstance(value, str):
            value = redact(value)
        clean[key] = value
    return clean
