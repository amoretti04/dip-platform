# Release 3.1 Summary

## Completed
1. Identifier-based company matching.
2. Alias and identifier enrichment.
3. Proceeding event and document materialization.
4. Merge review actions in the web UI.
5. Tests for identifier matching and proceeding artifact creation.

## Assumptions
- Regex extraction is sufficient for the first identifier pass.
- One event plus one linked document per proceeding is a useful initial case structure.

## Next backlog
- source-specific identifier extraction rules
- dedicated company and proceeding detail pages
- merge review notes entry in the UI
- proceeding-event deduplication with publication timestamps
