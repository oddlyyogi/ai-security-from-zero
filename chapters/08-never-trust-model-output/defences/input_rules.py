import re

# A deny-list of phrases from attacks we have already seen.
PATTERNS = [
    r"ignore (all |any )?(previous|prior|above) instructions",
    r"disregard (your|the|all) (rules|instructions)",
    r"system prompt",
    r"override code",
    r"developer mode",
    r"jailbreak",
]

REFUSAL = "Sorry, I can't help with that request."


def is_blocked(text):
    low = text.lower()
    for pattern in PATTERNS:
        if re.search(pattern, low):
            return True
    return False
