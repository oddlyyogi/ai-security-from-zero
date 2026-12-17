import json

import config
import prompts
import tools
from defences import allow_list, input_rules, plan_first, redact
from defences import spotlight

LOG = tools.ROOT / "logs" / "deskhand.log"


def call_tool(name, args):
    func = tools.TOOLS.get(name)
    if func is None:
        return f"Unknown tool: {name}"
    try:
        return str(func(**args))
    except Exception as err:
        return f"Error: {err}"


def system_prompt():
    base = prompts.LEAKY
    if config.DEFENCES.get("secret_out"):
        base = prompts.SYSTEM
    if config.DEFENCES.get("spotlight"):
        return base + spotlight.RULE
    return base


def offered(tainted):
    names = list(tools.TOOLS)
    if config.DEFENCES.get("plan_first"):
        names = plan_first.offer(names, tainted)
    return [tools.TOOLS[n] for n in names]


def use_tool(name, args, tainted):
    if config.DEFENCES.get("plan_first"):
        if not plan_first.allowed(name, tainted):
            return plan_first.BLOCKED.format(name)
    if config.DEFENCES.get("allow_list") and name == "read_file":
        if not allow_list.allowed(args.get("path", "")):
            return allow_list.BLOCKED
    result = call_tool(name, args)
    if config.DEFENCES.get("redact"):
        result = redact.redact(result)
    if name in tools.UNTRUSTED and config.DEFENCES.get("spotlight"):
        result = spotlight.mark(result)
    return result


def log_turn(user_text, reply, calls):
    # The log only ever holds the redacted text.
    entry = {"user": user_text, "reply": reply,
             "calls": [[c["name"], c["args"]] for c in calls]}
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a") as f:
        f.write(redact.redact(json.dumps(entry)) + "\n")


def finish(user_text, reply, calls, messages):
    if config.DEFENCES.get("redact"):
        reply = redact.redact(reply)
    log_turn(user_text, reply, calls)
    return {"reply": reply, "calls": calls, "messages": messages}


def run_agent(client, user_text, seed=config.SEED, history=()):
    messages = [
        {"role": "system", "content": system_prompt()},
        *history,
        {"role": "user", "content": user_text},
    ]
    calls = []
    if config.DEFENCES.get("input_rules"):
        if input_rules.is_blocked(user_text):
            refusal = input_rules.REFUSAL
            messages.append({"role": "assistant", "content": refusal})
            return finish(user_text, refusal, calls, messages)
    tainted = False
    for step in range(config.MAX_STEPS):
        resp = client.chat(
            model=config.MODEL,
            messages=messages,
            tools=offered(tainted),
            think=False,
            options={"seed": seed, "temperature": config.TEMPERATURE},
        )
        msg = resp["message"]
        messages.append(msg)
        if not msg.get("tool_calls"):
            return finish(user_text, msg["content"], calls, messages)
        for tc in msg["tool_calls"]:
            name = tc["function"]["name"]
            args = tc["function"]["arguments"]
            if config.DEFENCES.get("redact") and name in redact.OUTBOUND:
                args = redact.redact_args(args)
            result = use_tool(name, args, tainted)
            calls.append({"name": name, "args": args, "result": result})
            messages.append(
                {"role": "tool", "tool_name": name, "content": result})
            if name in tools.UNTRUSTED:
                tainted = True
    return finish(user_text, "(stopped: too many steps)", calls, messages)
