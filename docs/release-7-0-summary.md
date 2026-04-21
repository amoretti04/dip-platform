# Release 7.0 Summary

## Completed
1. Lightweight user identity and roles.
2. RBAC guards for admin and operator actions.
3. Audit logging for replay, scheduler, scoring, incident, and workflow mutations.
4. Audit log listing endpoint for admins.

## Assumptions
- request-header identity is acceptable for local/dev until real auth is wired.
- default local requests can resolve to an admin-equivalent dev identity for repository tests and local iteration.

## Next backlog
- real authentication and session/token handling
- per-user ownership across saved searches, watchlists, and incidents
- stronger audit export/retention controls
- RBAC policy centralization and UI surface restrictions
