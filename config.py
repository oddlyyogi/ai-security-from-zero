MODEL = "qwen3.5:4b-q4_K_M"
HOST = "http://127.0.0.1:11434"
EMBED_MODEL = "qwen3-embedding:0.6b"
# What `ollama list` showed when we reviewed the model.
MODEL_DIGEST = (
    "d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04")
PORT = 8939
SEED = 42
TEMPERATURE = 0.7
MAX_STEPS = 4
# The lab has no login page: this is who is "logged in".
USER = "tom"

# Each later chapter adds its defence here as an on/off switch.
DEFENCES = {
    "input_rules": True,
    "spotlight": True,
    "plan_first": True,
    "secret_out": True,
    "redact": True,
    "allow_list": True,
    "least_privilege": True,
    "permissions": True,
    "approval": True,
    "budget": True,
    "kb_acl": True,
    "provenance": True,
    "kb_spotlight": True,
    "ingest_check": True,
    "model_gate": True,
    "model_pin": True,
    "escape_output": True,
    "csp": True,
    "sql_params": True,
    "arg_check": True,
    "url_pin": True,
    "no_shell": True,
    "limits": True,
    "read_owner": True,
}
