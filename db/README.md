# PostgreSQL

schema.sql creates migration version 1. python -m db.migrate runs it explicitly with MIGRATION_DATABASE_URL (or DATABASE_URL). python -m db.bootstrap additionally creates/updates traffic_api and traffic_collector login roles using READER_PASSWORD and WRITER_PASSWORD from the environment.

The API reader has SELECT only. The collector writer can add/delete snapshots/incidents and attempts, and read/update collection state. Migration credentials belong only to the owner-run setup Job. The local Compose example intentionally uses one development owner account; GKE uses separate DSNs.

store.py reads each response in one repeatable-read transaction. publish inserts the whole validated snapshot and activates it in one transaction. Rollback preserves the previous active dataset. Keep the latest 24 complete snapshots and one day of request-attempt history; snapshot history is for operational recovery, not a promised long-term analytics product.

Tests with TEST_DATABASE_URL require a disposable *_test database and include rollback, shared visibility, empty readiness, lock exclusion, durable quota and cooldown. Never point destructive tests at the app database. Backup/restore testing remains a deployment task; do not commit real-data dumps or secrets.
