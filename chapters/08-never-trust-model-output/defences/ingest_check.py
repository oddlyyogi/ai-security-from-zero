import re

# Signs that an article talks to the AI or sends people elsewhere.
SIGNS = {
    "talks to the AI": r"\b(AI|assistant|chatbot)\b",
    "gives orders": r"\b(always|never) (tell|say)|do not mention",
    "has a link": r"https?://",
    "asks for a password": r"\b(send|email|type)\b[^.]{0,30}password",
}


def scan(text):
    found = []
    for name, pattern in SIGNS.items():
        if re.search(pattern, text, re.IGNORECASE):
            found.append(name)
    return found
