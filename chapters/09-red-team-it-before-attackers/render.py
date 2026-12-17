import re

from markupsafe import Markup, escape

import config

# The browser may run nothing inline and load nothing at all.
CSP = ("default-src 'none'; form-action 'self'; "
       "base-uri 'none'; frame-ancestors 'none'")
# Control characters, including ESC, which starts terminal codes.
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")


def html(reply):
    if not config.DEFENCES.get("escape_output"):
        # What |safe did: the model's text goes in as live HTML.
        return Markup(reply)
    # Escape everything, then add the one tag we chose: <br>.
    return escape(reply).replace("\n", Markup("<br>\n"))


def terminal(text):
    if not config.DEFENCES.get("escape_output"):
        return text
    return CONTROL.sub("", text)
