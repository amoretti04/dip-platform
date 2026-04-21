# Release 5.2 Architecture Note

## Goal
Decouple multilingual enrichment from a single translation implementation and prepare search for a later OpenSearch rollout.

## Scope shipped
- translation provider interface with heuristic provider default
- keyword-pack aware normalization hooks sourced from source cards
- search capability endpoint and explicit adapter contract
- OpenSearch adapter stub for future integration

## Design choices
- Translation providers return both translated text and confidence.
- Source-card keyword packs feed multilingual normalization without hardcoding source logic into the platform core.
- Search callers now have visibility into the active adapter and future-compatible adapter options.

## Known gaps
- no live OpenSearch adapter yet
- keyword-pack mapping depends on source-card coverage quality
- translation provider selection is global, not per-source
