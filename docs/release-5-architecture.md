# Release 5 Architecture Note

## Goal
Introduce a first multilingual ingestion and search layer while preserving original-language evidence.

## Scope shipped
- language detection service
- English translation enrichment field on extracted records
- original-language preservation in payload metadata
- multilingual record search over original and translated text
- UI search panel for multilingual discovery

## Design choices
- Original text is preserved as the authoritative analyst-facing source text.
- Translation is stored as a derived field and never overwrites the original.
- The translation service is isolated so it can later swap to a real provider.
- Search uses the relational store for now; dedicated search infrastructure can replace it later.

## Known gaps
- No external translation provider yet.
- Language detection is heuristic.
- Search ranking is simple substring matching.
