class FakeClient:
    """Plays back scripted model replies, one per chat() call."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.seen = []

    def chat(self, **kwargs):
        self.seen.append(kwargs)
        return {"message": self.replies.pop(0)}


def tool_call(name, **args):
    call = {"function": {"name": name, "arguments": args}}
    return {"role": "assistant", "content": "", "tool_calls": [call]}


def answer(text):
    return {"role": "assistant", "content": text}
