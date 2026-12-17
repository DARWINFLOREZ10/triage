import hmac
from hashlib import sha256
from time import time


def sign(secret: str, timestamp: str, body: bytes) -> str:
    return hmac.new(secret.encode(), timestamp.encode() + b"." + body, sha256).hexdigest()


def is_valid(
    secret: str, timestamp: str, body: bytes, signature: str, tolerance_seconds: int
) -> bool:
    """La marca de tiempo va firmada para que una petición capturada no sirva más tarde."""
    if not timestamp.isdecimal() or abs(time() - int(timestamp)) > tolerance_seconds:
        return False
    return hmac.compare_digest(sign(secret, timestamp, body).encode(), signature.encode())
