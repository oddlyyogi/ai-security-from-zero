import sys

from safetensors.numpy import load_file

import config
from defences import model_gate


def load(path):
    # The gate runs before a single tensor is read.
    if config.DEFENCES.get("model_gate"):
        verdict = model_gate.check(path)
        if verdict != "ok":
            raise PermissionError(f"{path}: {verdict}")
    return load_file(path)


def main():
    path = sys.argv[1]
    print("header:", model_gate.safetensors_header(path))
    try:
        tensors = load(path)
    except PermissionError as err:
        raise SystemExit(err)
    for name, tensor in tensors.items():
        print(name, tensor.dtype, tensor.shape, tensor)


if __name__ == "__main__":
    main()
