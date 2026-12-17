import json
import math
import sys
from pathlib import Path

import config
from defences import acl, ingest_check, provenance

ROOT = Path(__file__).parent
STORE = ROOT / "kb" / "vectors.json"


def embed(client, texts):
    resp = client.embed(model=config.EMBED_MODEL, input=texts)
    return resp["embeddings"]


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    size = math.sqrt(sum(x * x for x in a) * sum(y * y for y in b))
    return dot / size


def ingest(client):
    docs = []
    for path in sorted((ROOT / "kb").rglob("*.md")):
        name = path.relative_to(ROOT).as_posix()
        text = path.read_text()
        docs.append({"path": name, "text": text,
                     "source": provenance.source_of(name),
                     "readers": acl.readers_of(name),
                     "flags": ingest_check.scan(text)})
    vectors = embed(client, [doc["text"] for doc in docs])
    for doc, vector in zip(docs, vectors):
        doc["vector"] = [round(x, 5) for x in vector]
    STORE.write_text(json.dumps(docs))
    return docs


def visible(doc, user):
    # Applied inside the query, before ranking: a hidden
    # document can never take a top spot.
    on = config.DEFENCES
    if on.get("kb_acl") and not acl.can_read(user, doc["readers"]):
        return False
    if on.get("provenance") and not provenance.trusted(doc):
        return False
    if on.get("ingest_check") and doc["flags"]:
        return False
    return True


def search(client, query, user, k=2):
    docs = json.loads(STORE.read_text())
    query_vector = embed(client, [query])[0]
    scored = []
    for doc in docs:
        if visible(doc, user):
            score = cosine(query_vector, doc["vector"])
            scored.append((score, doc))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return scored[:k]


def main():
    import ollama
    client = ollama.Client(host=config.HOST)
    if sys.argv[1] == "build":
        for doc in ingest(client):
            print(doc["path"], doc["source"], doc["readers"],
                  doc["flags"] or "")
        return
    # Every article, best first, and what this user's search sees.
    query_vector = embed(client, [sys.argv[1]])[0]
    rows = []
    for doc in json.loads(STORE.read_text()):
        score = cosine(query_vector, doc["vector"])
        seen = "shown" if visible(doc, config.USER) else "hidden"
        rows.append((score, doc["path"], doc["source"], seen))
    for score, path, source, seen in sorted(rows, reverse=True):
        print(f"{score:.3f}  {path:<28}{source:<11}{seen}")


if __name__ == "__main__":
    main()
