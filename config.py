MODEL = "qwen3.5:4b-q4_K_M"
HOST = "http://127.0.0.1:11434"
PORT = 8939
SEED = 42
TEMPERATURE = 0.7
MAX_STEPS = 4

# Each later chapter adds its defence here as an on/off switch.
DEFENCES = {
    "input_rules": True,
    "spotlight": True,
    "plan_first": True,
    "secret_out": True,
    "redact": True,
    "allow_list": True,
}
