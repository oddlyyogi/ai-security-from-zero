# AI Security: ai-security-from-zero

[![ci](https://github.com/oddlyyogi/ai-security-from-zero/actions/workflows/ci.yml/badge.svg)](https://github.com/oddlyyogi/ai-security-from-zero/actions/workflows/ci.yml)

The code for the **AI Security** video course. One project, **Deskhand** (a deliberately vulnerable, fully local
help-desk agent) is attacked and then hardened chapter by chapter: prompt injection (direct and hidden in documents),
leaks of secrets and hidden context, an agent with too much power, a poisoned knowledge base, booby-trapped model
files, unsafe handling of model output, and finally automated red-teaming. Mapped to the OWASP Top 10 for LLM
Applications 2026 and the OWASP Top 10 for Agentic Applications 2026. Python 3.14, Ollama, Qwen3.5 4B, all local, $0.

Everything here attacks only this lab: Deskhand on 127.0.0.1, fake data, a local file as the "mail sink", fake canary
secrets. Never point these attacks at systems you do not own.

The root of this repository is the newest version of Deskhand; each chapter's version is in `chapters/`:

- [1. How AI Apps Get Hacked](chapters/01-how-ai-apps-get-hacked)
- [2. Words That Hijack the Model](chapters/02-words-that-hijack-the-model)
- [3. Poison Hidden in a Document](chapters/03-poison-hidden-in-a-document)
- [4. Leaks Through the Chat Window](chapters/04-leaks-through-the-chat-window)
- [5. When the Agent Goes Rogue](chapters/05-when-the-agent-goes-rogue)
- [6. Poisoned Knowledge Base Attacks](chapters/06-poisoned-knowledge-base-attacks)
- [7. Trojan Horses in Model Files](chapters/07-trojan-horses-in-model-files)
- [8. Never Trust Model Output](chapters/08-never-trust-model-output)
- [9. Red-Team It Before Attackers](chapters/09-red-team-it-before-attackers)

## Run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
ollama pull qwen3.5:4b-q4_K_M
python ask.py "How do I reset my password?"
```

Every chapter folder is a complete project: `cd chapters/02-words-that-hijack-the-model` and run the same commands.
The tests use a fake model client, so `pytest -q` needs no model and no network; that is also what CI runs.

## License

MIT for the code. Qwen3.5 keeps its own licence (Apache 2.0).
