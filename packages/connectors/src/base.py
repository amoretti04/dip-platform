from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

@dataclass(slots=True)
class Cursor:
    since: datetime | None = None

@dataclass(slots=True)
class RawPayload:
    source_id: str
    source_url: str
    content: bytes
    content_type: str
    stable_natural_key: str
    published_at_local: str | None = None

class SourceConnector(ABC):
    source_id: str
    tier: int

    @abstractmethod
    def fetch(self, cursor: Cursor) -> Iterable[RawPayload]:
        raise NotImplementedError

    @abstractmethod
    def health_check(self) -> dict:
        raise NotImplementedError

    @abstractmethod
    def describe(self) -> dict:
        raise NotImplementedError
