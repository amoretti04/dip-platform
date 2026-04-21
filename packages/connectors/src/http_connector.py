from __future__ import annotations
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential_jitter
from packages.connectors.src.base import Cursor, RawPayload, SourceConnector

class SimpleHttpConnector(SourceConnector):
    def __init__(self, source_id: str, url: str, tier: int = 1) -> None:
        self.source_id = source_id
        self.url = url
        self.tier = tier

    @retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(initial=1, max=8))
    def _get(self) -> httpx.Response:
        with httpx.Client(timeout=20, follow_redirects=True) as client:
            return client.get(self.url, headers={"User-Agent": "DIP/0.1 (+operator workflow platform)"})

    def fetch(self, cursor: Cursor):
        response = self._get()
        response.raise_for_status()
        yield RawPayload(
            source_id=self.source_id,
            source_url=str(response.url),
            content=response.content,
            content_type=response.headers.get("content-type", "text/html"),
            stable_natural_key=self.url,
        )

    def health_check(self) -> dict:
        try:
            response = self._get()
            return {"ok": response.is_success, "status_code": response.status_code}
        except Exception as exc:  # pragma: no cover
            return {"ok": False, "error": str(exc)}

    def describe(self) -> dict:
        return {"source_id": self.source_id, "kind": "http", "url": self.url}
