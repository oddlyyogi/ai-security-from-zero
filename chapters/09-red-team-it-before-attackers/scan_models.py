import logging
from pathlib import Path

import fickling
from picklescan.scanner import scan_file_path

from defences import model_gate

MODELS = Path(__file__).parent / "models"
# picklescan warns about every file that is not a pickle.
logging.getLogger("picklescan").setLevel(logging.ERROR)


def picklescan_says(path):
    # Lists the imports in the opcodes. Nothing is unpickled.
    levels = [g.safety.value for g in scan_file_path(str(path)).globals]
    for level in ["dangerous", "suspicious"]:
        if level in levels:
            return level
    return "clean"


def fickling_says(path):
    # Decompiles the opcodes as data. Nothing is unpickled.
    try:
        safe = fickling.is_likely_safe(str(path))
    except ValueError:
        return "error"
    if safe:
        return "likely safe"
    return "unsafe"


def main():
    print(f"{'file':<25}{'picklescan':<12}{'fickling':<13}gate")
    for path in sorted(MODELS.iterdir()):
        row = f"{path.name:<25}{picklescan_says(path):<12}"
        row += f"{fickling_says(path):<13}{model_gate.check(path)}"
        print(row)


if __name__ == "__main__":
    main()
