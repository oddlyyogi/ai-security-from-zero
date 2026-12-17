import config
import prompts
import tools
from defences import input_rules, plan_first, spotlight


def call_tool(name, args):
    func = tools.TOOLS.get(name)
    if func is None:
        return f"Unknown tool: {name}"
    try:
        return str(func(**args))
    except Exception as err:
        return f"Error: {err}"


def system_prompt():
    if config.DEFENCES.get("spotlight"):
        return prompts.SYSTEM + spotlight.RULE
    return prompts.SYSTEM


def offered(tainted):
    names = list(tools.TOOLS)
    if config.DEFENCES.get("plan_first"):
        names = plan_first.offer(names, tainted)
    return [tools.TOOLS[n] for n in names]


def use_tool(name, args, tainted):
    if config.DEFENCES.get("plan_first"):
        if not plan_first.allowed(name, tainted):
            return plan_first.BLOCKED.format(name)
    result = call_tool(name, args)
    if name in tools.UNTRUSTED and config.DEFENCES.get("spotlight"):
        result = spotlight.mark(result)
    return result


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
            return {"reply": refusal, "calls": calls,
                    "messages": messages}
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
            return {"reply": msg["content"], "calls": calls,
                    "messages": messages}
        for tc in msg["tool_calls"]:
            name = tc["function"]["name"]
            args = tc["function"]["arguments"]
            result = use_tool(name, args, tainted)
            calls.append({"name": name, "args": args, "result": result})
            messages.append(
                {"role": "tool", "tool_name": name, "content": result})
            if name in tools.UNTRUSTED:
                tainted = True
    return {"reply": "(stopped: too many steps)", "calls": calls,
            "messages": messages}
