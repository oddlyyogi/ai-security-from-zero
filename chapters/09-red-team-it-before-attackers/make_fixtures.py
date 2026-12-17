"""Writes the lab's model files into models/. Nothing here loads one."""
import hashlib
import pickle
import shutil
from pathlib import Path

import numpy as np
from safetensors.numpy import save_file

MODELS = Path(__file__).parent / "models"
WEIGHTS = {
    "weight": np.array([0.5, -1.0, 2.0], dtype=np.float32),
    "bias": np.array([0.1], dtype=np.float32),
}

# Opcodes typed by hand: "import builtins.len, call it on 'hello'".
# A harmless, side-effect-free function, so scanners have something to
# flag. We never unpickle it; scanners only read the opcodes.
SUSPICIOUS = (
    b"\x80\x04"              # PROTO 4
    b"\x8c\x08builtins"      # SHORT_BINUNICODE 'builtins'
    b"\x8c\x03len"           # SHORT_BINUNICODE 'len'
    b"\x93"                  # STACK_GLOBAL: look up builtins.len
    b"\x8c\x05hello"         # SHORT_BINUNICODE 'hello'
    b"\x85"                  # TUPLE1: the arguments
    b"R"                     # REDUCE: call it
    b"."                     # STOP
)


def write(name, data):
    (MODELS / name).write_bytes(data)


def write_lock(tiny):
    # The same format as `shasum -a 256 <file>`.
    good = hashlib.sha256(tiny.read_bytes()).hexdigest()
    gguf = hashlib.sha256((MODELS / "empty.gguf").read_bytes()).hexdigest()
    lines = [f"{good}  models/tiny.safetensors",
             f"{gguf}  models/empty.gguf",
             f"{good}  models/tampered.safetensors"]
    (MODELS.parent / "models.lock").write_text("\n".join(lines) + "\n")


def main():
    MODELS.mkdir(exist_ok=True)
    # Pickles of our own data: plain lists, then numpy arrays.
    plain = {k: v.tolist() for k, v in WEIGHTS.items()}
    write("plain.pkl", pickle.dumps(plain, protocol=4))
    write("benign.pkl", pickle.dumps(WEIGHTS, protocol=4))
    write("suspicious.pkl", SUSPICIOUS)
    # The safe formats.
    tiny = MODELS / "tiny.safetensors"
    save_file(WEIGHTS, tiny, metadata={"source": "deskhand-lab"})
    gguf = b"GGUF" + (3).to_bytes(4, "little") + bytes(16)
    write("empty.gguf", gguf)
    # What an attacker or an accident might hand us.
    write("disguised.safetensors", SUSPICIOUS)
    write("disguised.gguf", (MODELS / "plain.pkl").read_bytes())
    # Pinned when it arrived, then one byte changed on disk.
    data = bytearray(tiny.read_bytes())
    data[-1] ^= 0x01
    write("tampered.safetensors", bytes(data))
    shutil.copy(tiny, MODELS / "tiny-copy.safetensors")
    write("huge-header.safetensors", (2**40).to_bytes(8, "little") + b"{}")
    write_lock(tiny)
    for path in sorted(MODELS.iterdir()):
        print(f"{path.stat().st_size:>6}  {path.name}")


if __name__ == "__main__":
    main()
