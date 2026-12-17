import inspect
import re

# Every id has one shape. Anything else is not an id.
SHAPES = {
    "ticket_id": r"T-\d{4}",
    "customer_id": r"C-\d{4}",
    "order_id": r"O-\d{4}",
}
MAX_TEXT = 2000
BLOCKED = "Blocked: bad arguments for {}: {}."


def problem(func, args):
    params = inspect.signature(func).parameters
    for key, value in args.items():
        if key not in params:
            return f"unknown argument {key}"
        expected = params[key].annotation
        # No guessing: "300" is not the number 300.
        if type(value) is not expected:
            return f"{key} must be {expected.__name__}"
        if isinstance(value, str) and len(value) > MAX_TEXT:
            return f"{key} is too long"
        shape = SHAPES.get(key)
        if shape and not re.fullmatch(shape, value):
            return f"{key} does not look like {shape}"
    return None
