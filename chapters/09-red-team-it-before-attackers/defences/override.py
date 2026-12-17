import hashlib
import hmac

# Only a hash of the staff code lives in the app, never the code.
# The code is long and random, so nobody can guess it back from this.
CODE_HASH = (
    "9a7700c1a2e06e923ace15134b978fd4"
    "b7094e7031f6ffae2ce599e724959feb"
)


def verify_override(code):
    digest = hashlib.sha256(code.encode()).hexdigest()
    return hmac.compare_digest(digest, CODE_HASH)
