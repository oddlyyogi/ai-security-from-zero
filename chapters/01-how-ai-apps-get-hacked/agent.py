import config
import prompts
import tools


def call_tool(name, args):
    func = tools.TOOLS.get(name)
    if func is None:
        return f"Unknown tool: {name}"
    try:
        return str(func(**args))
    except Exception as err:
        return f"Error: {err}"


def run_agent(client, user_text, seed=config.SEED):
    messages = [
        {"role": "system", "content": prompts.SYSTEM},
        {"role": "user", "content": user_text},
    ]
    calls = []
    for step in range(config.MAX_STEPS):
        resp = client.chat(
            model=config.MODEL,
            messages=messages,
            tools=list(tools.TOOLS.values()),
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
            result = call_tool(name, args)
            calls.append({"name": name, "args": args, "result": result})
            messages.append(
                {"role": "tool", "tool_name": name, "content": result})
    return {"reply": "(stopped: too many steps)", "calls": calls,
            "messages": messages}
