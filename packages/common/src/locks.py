from __future__ import annotations
from contextlib import contextmanager
from dataclasses import dataclass
from threading import Lock
import time
import redis
from packages.common.src.config import get_settings

class SourceBusyError(RuntimeError):
    pass

class BaseLockManager:
    @contextmanager
    def source_lock(self, source_id: str, ttl_seconds: int = 1800):
        raise NotImplementedError

class RedisLockManager(BaseLockManager):
    def __init__(self, redis_url: str | None = None) -> None:
        self.client = redis.Redis.from_url(redis_url or get_settings().redis_url, decode_responses=True)

    @contextmanager
    def source_lock(self, source_id: str, ttl_seconds: int = 1800):
        key = f"dip:source-lock:{source_id}"
        acquired = self.client.set(key, str(time.time()), nx=True, ex=ttl_seconds)
        if not acquired:
            raise SourceBusyError(f"Source {source_id} is already running")
        try:
            yield key
        finally:
            self.client.delete(key)

class InMemoryLockManager(BaseLockManager):
    _guard = Lock()
    _held: set[str] = set()

    @contextmanager
    def source_lock(self, source_id: str, ttl_seconds: int = 1800):
        del ttl_seconds
        with self._guard:
            if source_id in self._held:
                raise SourceBusyError(f"Source {source_id} is already running")
            self._held.add(source_id)
        try:
            yield source_id
        finally:
            with self._guard:
                self._held.discard(source_id)
