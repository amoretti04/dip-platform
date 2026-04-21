from __future__ import annotations
from pathlib import Path
import yaml
from packages.common.src.config import get_settings

class SourceCardRepository:
    def __init__(self, root: str | None = None) -> None:
        self.root = Path(root or get_settings().source_card_root)

    def load(self, source_id: str) -> dict:
        path = self.root / f"{source_id}.yaml"
        if not path.exists():
            raise FileNotFoundError(f"Source card not found for {source_id}")
        return yaml.safe_load(path.read_text(encoding="utf-8"))
