import config

REFUSED = ("Refusing to start: {} is not the pinned model.\n"
           "  pinned: {}\n"
           "  found:  {}")


def digest_of(client, name):
    # Ollama's /api/tags lists every local model with its digest.
    for model in client.list()["models"]:
        if model["model"] == name:
            return model["digest"]
    return None


def require(client):
    if not config.DEFENCES.get("model_pin"):
        return
    found = digest_of(client, config.MODEL)
    if found != config.MODEL_DIGEST:
        message = REFUSED.format(config.MODEL, config.MODEL_DIGEST, found)
        raise SystemExit(message)
