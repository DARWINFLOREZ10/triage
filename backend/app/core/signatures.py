import hmac
from hashlib import sha256
from time import time


def sign(secret: str, timestamp: str, body: bytes) -> str:
    return hmac.new(secret.encode(), timestamp.encode() + b"." + body, sha256).hexdigest()


def is_valid(
    secret: str, timestamp: str, body: bytes, signature: str, tolerance_seconds: int
) -> bool:
    """The timestamp is signed so that a captured request cannot be replayed later."""
    if not timestamp.isdecimal() or abs(time() - int(timestamp)) > tolerance_seconds:
        return False
    return hmac.compare_digest(sign(secret, timestamp, body).encode(), signature.encode())
