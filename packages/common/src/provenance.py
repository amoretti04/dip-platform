from __future__ import annotations
import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone

def stable_sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def build_record_uid(source_id: str, stable_natural_key: str, published_at: str | None) -> str:
    raw = f"{source_id}|{stable_natural_key}|{published_at or ''}"
    return f"sha256:{stable_sha256(raw)}"

@dataclass(slots=True)
class ProvenanceEnvelope:
    record_uid: str
    source_id: str
    source_url: str
    fetched_at_utc: str
    published_at_local: str | None
    raw_object_key: str
    raw_sha256: str
    parser_version: str
    extractor_run_id: str
    data_owner: str
    legal_basis: str

    @classmethod
    def create(
        cls,
        *,
        source_id: str,
        source_url: str,
        stable_natural_key: str,
        published_at_local: str | None,
        raw_object_key: str,
        raw_bytes: bytes,
        parser_version: str,
        extractor_run_id: str,
        data_owner: str,
        legal_basis: str,
    ) -> "ProvenanceEnvelope":
        return cls(
            record_uid=build_record_uid(source_id, stable_natural_key, published_at_local),
            source_id=source_id,
            source_url=source_url,
            fetched_at_utc=datetime.now(timezone.utc).isoformat(),
            published_at_local=published_at_local,
            raw_object_key=raw_object_key,
            raw_sha256=hashlib.sha256(raw_bytes).hexdigest(),
            parser_version=parser_version,
            extractor_run_id=extractor_run_id,
            data_owner=data_owner,
            legal_basis=legal_basis,
        )
