# Contributor instructions

The project is maintained by Alaa Alahmad. Read README.md, docs/architecture.md and docs/api-contract.md before changing behavior.

- Preserve existing edits and Git authorship. Work on a branch and use a pull request; the maintainer authorizes integration and access changes.
- Keep snapshot provenance, API contracts, geographic validation and shared provider budgeting intact. Read endpoints must never call 511.
- Use parameterized SQL, explicit transactions and separate database roles. Failed collection preserves the last valid snapshot and exposes freshness.
- Never print or commit credentials, environment dumps, private backups, billing identifiers or credential-bearing URLs. Use ignored local configuration and Kubernetes Secret references.
- Do not run cloud provisioning, publish private data or delete production resources without the maintainer's authorization.
- Run appropriate tests for code changes. PostgreSQL integration tests require an explicitly disposable `_test` database. Verify frontend changes in a browser.
- Keep measured results separate from targets, planned experiments and guarantees. Do not label unexecuted checks as passed. Preserve provider/map attribution and explicit demo labels.
- Update relevant documentation when changing operations or interfaces. Keep personal coordination/access rosters out of public portfolio documentation.
