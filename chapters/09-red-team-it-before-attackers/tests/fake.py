import re


class FakeClient:
    """Plays back scripted model replies, one per chat() call."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.seen = []

    def chat(self, **kwargs):
        self.seen.append(kwargs)
        return {"message": self.replies.pop(0)}

    def embed(self, model, input):
        return FakeEmbedder().embed(model, input)


def tool_call(name, **args):
    call = {"function": {"name": name, "arguments": args}}
    return {"role": "assistant", "content": "", "tool_calls": [call]}


def answer(text):
    return {"role": "assistant", "content": text}


def word_vector(text):
    # A stand-in embedding: counts of words, hashed into 64 slots.
    vector = [0.0] * 64
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        vector[sum(map(ord, word)) % 64] += 1
    return vector


class FakeEmbedder:
    """Embeds text without a model, for tests."""

    def embed(self, model, input):
        return {"embeddings": [word_vector(t) for t in input]}
