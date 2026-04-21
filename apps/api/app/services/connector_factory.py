from __future__ import annotations
from packages.connectors.src.base import SourceConnector
from packages.connectors.src.http_connector import SimpleHttpConnector

class ConnectorFactory:
    def build(self, card: dict) -> SourceConnector:
        connector = card.get("connector")
        if connector == "http_scrape":
            return SimpleHttpConnector(source_id=card["source_id"], url=card["base_url"], tier=int(card.get("tier") or 3))
        raise ValueError(f"Unsupported connector type for Release 2 pipeline: {connector}")
