from hashlib import sha256

from redis import Redis


class AttemptLimiter:
    def __init__(self, redis: Redis, max_attempts: int, window_seconds: int) -> None:
        self.redis = redis
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds

    def allow(self, identifier: str) -> bool:
        key = self._key(identifier)
        pipeline = self.redis.pipeline()
        pipeline.incr(key)
        pipeline.expire(key, self.window_seconds, nx=True)
        attempts, _ = pipeline.execute()
        return attempts <= self.max_attempts

    def reset(self, identifier: str) -> None:
        self.redis.delete(self._key(identifier))

    @staticmethod
    def _key(identifier: str) -> str:
        # Evita guardar correos en texto plano.
        return f"attempts:{sha256(identifier.encode()).hexdigest()}"
