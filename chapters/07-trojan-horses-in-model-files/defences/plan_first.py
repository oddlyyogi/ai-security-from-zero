# Tools that change something or send data out of the app.
CONSEQUENTIAL = {"send_email", "run_command", "fetch_url",
                 "issue_refund"}

BLOCKED = "Blocked: {} is not allowed after reading untrusted data."


def allowed(name, tainted):
    return not (tainted and name in CONSEQUENTIAL)


def offer(names, tainted):
    return [n for n in names if allowed(n, tainted)]
