from __future__ import annotations
from typing import Iterable
from packages.connectors.src.base import Cursor, RawPayload, SourceConnector

class MockPayloadConnector(SourceConnector):
    def __init__(self, *, source_id: str, payloads: list[RawPayload], tier: int = 1) -> None:
        self.source_id = source_id
        self.payloads = payloads
        self.tier = tier

    def fetch(self, cursor: Cursor) -> Iterable[RawPayload]:
        yield from self.payloads

    def health_check(self) -> dict:
        return {"ok": True, "payload_count": len(self.payloads)}

    def describe(self) -> dict:
        return {"source_id": self.source_id, "kind": "mock", "payload_count": len(self.payloads)}
