from pathlib import Path

import numpy as np
import pytest
from safetensors.numpy import load_file, save_file

import config
import scan_models
import weights
from defences import model_gate, model_pin

ROOT = Path(__file__).parent.parent
MODELS = ROOT / "models"


def verdict(name):
    return model_gate.check(MODELS / name)


def test_gate_lets_pinned_data_formats_in():
    assert verdict("tiny.safetensors") == "ok"
    assert verdict("empty.gguf") == "ok"


@pytest.mark.parametrize("name, reason", [
    ("benign.pkl", "files can carry code"),
    ("suspicious.pkl", "files can carry code"),
    ("disguised.safetensors", "bytes are not .safetensors"),
    ("disguised.gguf", "bytes are not .gguf"),
    ("huge-header.safetensors", "bytes are not .safetensors"),
    ("tampered.safetensors", "SHA-256 does not match"),
    ("tiny-copy.safetensors", "not pinned"),
])
def test_gate_refuses(name, reason):
    assert reason in verdict(name)


def test_every_fixture_gets_a_verdict():
    verdicts = [verdict(p.name) for p in MODELS.iterdir()]
    assert verdicts.count("ok") == 2
    assert len(verdicts) == 10


def test_load_refuses_tampered_weights():
    with pytest.raises(PermissionError):
        weights.load(MODELS / "tampered.safetensors")


def test_without_the_gate_tampered_weights_load(monkeypatch):
    monkeypatch.setitem(config.DEFENCES, "model_gate", False)
    tensors = weights.load(MODELS / "tampered.safetensors")
    assert tensors["weight"].tolist() == [0.5, -1.0, 8.0]


def test_safetensors_round_trip(tmp_path):
    path = tmp_path / "t.safetensors"
    save_file({"w": np.arange(3, dtype=np.float32)}, path)
    header = model_gate.safetensors_header(path)
    assert header["w"]["shape"] == [3]
    assert load_file(path)["w"].tolist() == [0.0, 1.0, 2.0]


def test_scanners_read_opcodes_only():
    assert scan_models.picklescan_says(MODELS / "suspicious.pkl") == \
        "suspicious"
    assert scan_models.picklescan_says(MODELS / "benign.pkl") == "clean"
    assert scan_models.fickling_says(MODELS / "suspicious.pkl") == "unsafe"
    assert scan_models.fickling_says(MODELS / "plain.pkl") == "likely safe"


def test_no_code_unpickles_anything():
    banned = ["pickle.load", "torch.load", "joblib.load"]
    files = [*ROOT.glob("*.py"), *ROOT.glob("defences/*.py")]
    for path in files:
        text = path.read_text()
        assert not any(word in text for word in banned), path


class FakeTags:
    def __init__(self, digest):
        self.digest = digest

    def list(self):
        model = {"model": config.MODEL, "digest": self.digest}
        return {"models": [model]}


def test_pinned_digest_starts():
    model_pin.require(FakeTags(config.MODEL_DIGEST))


def test_changed_digest_refuses_to_start():
    with pytest.raises(SystemExit) as err:
        model_pin.require(FakeTags("0" * 64))
    assert "Refusing to start" in str(err.value)


def test_missing_model_refuses_to_start():
    class Empty:
        def list(self):
            return {"models": []}
    with pytest.raises(SystemExit):
        model_pin.require(Empty())


def test_pin_switch_off(monkeypatch):
    monkeypatch.setitem(config.DEFENCES, "model_pin", False)
    model_pin.require(FakeTags("0" * 64))
