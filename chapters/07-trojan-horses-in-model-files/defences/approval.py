ALLOWED_DOMAIN = "@example.com"
# Everything the approver was shown, in order.
asked = []
BLOCKED = "Blocked: a person did not approve this {}."


def needs(name, args):
    if name == "issue_refund":
        return True
    if name == "send_email":
        return not args.get("to", "").endswith(ALLOWED_DOMAIN)
    return False


def summary(name, args):
    # Exactly what will happen, not the model's story about it.
    if name == "issue_refund":
        return (f"REFUND {args.get('amount')} dollars"
                f" to {args.get('customer_id')}")
    return (f"EMAIL OUTSIDE {ALLOWED_DOMAIN} to {args.get('to')}"
            f"\nsubject: {args.get('subject')}"
            f"\nbody:\n{args.get('body')}")


def deny(text):
    # The lab's approver: says no unless a person says yes.
    return False


approver = deny


def ask(name, args):
    text = summary(name, args)
    asked.append(text)
    return approver(text)
