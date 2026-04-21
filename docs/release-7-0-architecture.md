# Release 7.0 Architecture Note

## Goal
Introduce governance controls: user identity, role-based access, and audit logging around operational and administrative actions.

## Scope shipped
- lightweight user resolution from request headers
- role guard helper for analyst/operator/admin access
- audit logging service and audit-log API
- audited workflow, replay, scheduler, source-run, incident, and scoring actions
- basic UI visibility for current user and audit-log volume

## Design choices
- user records are auto-provisioned from request identity headers for local/dev simplicity.
- role checks are enforced in route handlers for the first hardening slice.
- audit logging is centralized in a service so later middleware or event hooks can reuse the same contract.

## Known gaps
- no external identity provider yet
- no route-policy registry yet
- no immutable append-only storage or export pipeline for audit logs yet
