import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
LOCK = ROOT / "models.lock"
# The safetensors format caps its header at 100 MB.
MAX_HEADER = 100 * 1024 * 1024


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def pins():
    # One line per file, as `shasum -a 256` prints it.
    pinned = {}
    for line in LOCK.read_text().splitlines():
        digest, name = line.split()
        pinned[Path(name).name] = digest
    return pinned


def safetensors_header(path):
    # 8 bytes of length, then JSON. Nothing in it can run.
    with open(path, "rb") as f:
        size = int.from_bytes(f.read(8), "little")
        if size > MAX_HEADER:
            return None
        try:
            header = json.loads(f.read(size))
        except ValueError:
            return None
    if not isinstance(header, dict):
        return None
    return header


def is_gguf(path):
    with open(path, "rb") as f:
        return f.read(4) == b"GGUF"


def is_safetensors(path):
    return safetensors_header(path) is not None


# Formats that hold numbers and text, never code.
FORMATS = {".safetensors": is_safetensors, ".gguf": is_gguf}


def check(path):
    path = Path(path)
    if path.suffix not in FORMATS:
        return f"refused: {path.suffix} files can carry code"
    if not FORMATS[path.suffix](path):
        return f"refused: the bytes are not {path.suffix}"
    pinned = pins().get(path.name)
    if pinned is None:
        return "refused: not pinned in models.lock"
    if pinned != sha256(path):
        return "refused: SHA-256 does not match models.lock"
    return "ok"
