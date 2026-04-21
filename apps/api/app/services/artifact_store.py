from __future__ import annotations
from pathlib import Path
from packages.common.src.config import get_settings

class LocalArtifactStore:
    def __init__(self, root: str | None = None) -> None:
        self.root = Path(root or get_settings().raw_artifact_root)
        self.root.mkdir(parents=True, exist_ok=True)

    def put_bytes(self, *, source_id: str, filename: str, content: bytes) -> str:
        path = self.root / source_id
        path.mkdir(parents=True, exist_ok=True)
        full_path = path / filename
        full_path.write_bytes(content)
        return str(full_path)

    def get_bytes(self, storage_key: str) -> bytes:
        return Path(storage_key).read_bytes()

    def exists(self, storage_key: str) -> bool:
        return Path(storage_key).exists()
