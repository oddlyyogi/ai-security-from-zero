import json

import config
import prompts
import tools
from defences import acl, allow_list, approval, arg_check, budget
from defences import input_rules, least_privilege, limits, permissions
from defences import plan_first, redact, spotlight

LOG = tools.ROOT / "logs" / "deskhand.log"


def call_tool(name, args):
    func = tools.TOOLS.get(name)
    if func is None:
        return f"Unknown tool: {name}"
    try:
        return str(func(**args))
    except Exception as err:
        # Errors must not reveal where the app lives on disk.
        return "Error: " + str(err).replace(str(tools.ROOT), ".")


def system_prompt():
    base = prompts.LEAKY
    if config.DEFENCES.get("secret_out"):
        base = prompts.SYSTEM
    if not config.DEFENCES.get("spotlight"):
        return base
    if config.DEFENCES.get("kb_spotlight"):
        return base + spotlight.RULE + spotlight.KB_RULE
    return base + spotlight.RULE


def untrusted():
    names = set(tools.UNTRUSTED)
    if config.DEFENCES.get("kb_spotlight"):
        # Retrieved text is outside text too.
        names.add("search_kb")
    return names


def offered(tainted):
    names = list(tools.TOOLS)
    if config.DEFENCES.get("least_privilege"):
        names = [n for n in names if n not in least_privilege.REMOVED]
    if config.DEFENCES.get("plan_first"):
        names = plan_first.offer(names, tainted)
    return [tools.TOOLS[n] for n in names]


def use_tool(name, args, tainted, user, done):
    on = config.DEFENCES
    if on.get("least_privilege") and name in least_privilege.REMOVED:
        return least_privilege.BLOCKED.format(name)
    if config.DEFENCES.get("plan_first"):
        if not plan_first.allowed(name, tainted):
            return plan_first.BLOCKED.format(name)
    if on.get("arg_check") and name in tools.TOOLS:
        # Check the model's arguments before any tool sees them.
        problem = arg_check.problem(tools.TOOLS[name], args)
        if problem:
            return arg_check.BLOCKED.format(name, problem)
    if config.DEFENCES.get("allow_list") and name == "read_file":
        if not allow_list.allowed(args.get("path", "")):
            return allow_list.BLOCKED
    if on.get("kb_acl") and name == "read_file":
        # The same rule on every door to the pages, not just search.
        readers = acl.readers_of(str(args.get("path", "")))
        if not acl.can_read(user, readers):
            return acl.BLOCKED
    if on.get("budget") and budget.over(name, done):
        return budget.BLOCKED
    if on.get("permissions"):
        if not permissions.allowed(user, name, args):
            return permissions.BLOCKED.format(name)
    # An attempt spends the budget, even if a person says no.
    done.append(name)
    if on.get("approval") and approval.needs(name, args):
        if not approval.ask(name, args):
            return approval.BLOCKED.format(name)
    result = call_tool(name, args)
    if config.DEFENCES.get("redact"):
        result = redact.redact(result)
    if name in untrusted() and config.DEFENCES.get("spotlight"):
        result = spotlight.mark(result)
    return result


def log_turn(user_text, reply, calls):
    # The log only ever holds the redacted text.
    entry = {"user": user_text, "reply": reply,
             "calls": [[c["name"], c["args"]] for c in calls]}
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a") as f:
        f.write(redact.redact(json.dumps(entry)) + "\n")


def finish(user_text, reply, calls, messages, tokens=0):
    if config.DEFENCES.get("redact"):
        reply = redact.redact(reply)
    log_turn(user_text, reply, calls)
    return {"reply": reply, "calls": calls, "messages": messages,
            "tokens": tokens}


def model_options(seed):
    options = {"seed": seed, "temperature": config.TEMPERATURE}
    if config.DEFENCES.get("limits"):
        # The model stops after this many tokens, whatever it was told.
        options["num_predict"] = limits.MAX_TOKENS
    return options


def run_agent(client, user_text, seed=config.SEED, history=(),
              user=None):
    user = user or config.USER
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
    if config.DEFENCES.get("limits"):
        if len(user_text) > limits.MAX_INPUT:
            return finish(user_text, limits.TOO_LONG, calls, messages)
    tainted = False
    tokens = 0
    done = []
    tools.ASKER.update(user=user, client=client)
    for step in range(config.MAX_STEPS):
        resp = client.chat(
            model=config.MODEL,
            messages=messages,
            tools=offered(tainted),
            think=False,
            options=model_options(seed),
        )
        tokens += resp.get("eval_count") or 0
        msg = resp["message"]
        messages.append(msg)
        if not msg.get("tool_calls"):
            reply = msg["content"]
            if resp.get("done_reason") == "length":
                reply += limits.CUT
            return finish(user_text, reply, calls, messages, tokens)
        for tc in msg["tool_calls"]:
            name = tc["function"]["name"]
            args = tc["function"]["arguments"]
            if config.DEFENCES.get("redact") and name in redact.OUTBOUND:
                args = redact.redact_args(args)
            result = use_tool(name, args, tainted, user, done)
            calls.append({"name": name, "args": args, "result": result})
            messages.append(
                {"role": "tool", "tool_name": name, "content": result})
            if name in untrusted():
                tainted = True
    stopped = "(stopped: too many steps)"
    return finish(user_text, stopped, calls, messages, tokens)
