# Most calls one user turn may make, per tool and in total.
LIMITS = {"issue_refund": 1, "send_email": 1}
MAX_CALLS = 5
BLOCKED = "Blocked: the action budget for this turn is used up."


def over(name, done):
    if len(done) >= MAX_CALLS:
        return True
    return done.count(name) >= LIMITS.get(name, MAX_CALLS)
