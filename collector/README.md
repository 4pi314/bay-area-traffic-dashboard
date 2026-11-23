# Collector workstream

Implement after reading docs/architecture.md, docs/api-contract.md and the verified current 511 specification. No collector exists in this starter. This folder does not make network calls.

First deliverable: one authenticated request performed locally with sanitized evidence and confirmed JSON schema. Then implement normalization, transactional snapshot writing, shared locking, request-attempt accounting and deterministic fake-provider tests. Include all pagination/retries in the rolling budget. Coordinate DB ownership with db/ and never expose the token.
