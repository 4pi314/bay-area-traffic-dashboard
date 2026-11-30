# Database restore and security verification

Original assignment: Abdoulie E Bah. Completed by Alaa Alahmad on November 30, 2026, with AI assistance. The original assignee remains in the task history. This is isolated local verification, not a claim of a restored GKE deployment.

## Actual recovery exercise

A disposable local PostgreSQL 17.12 server held one synthetic snapshot with five incidents. The helper exported a custom-format pg_dump without owner/ACL entries, created a new uniquely named sibling database, restored with pg_restore --exit-on-error, then bootstrapped the intended reader/writer grants. It compared all snapshot/incident counts, the active snapshot ID and collection outcome. Before and after matched. The measured pg_restore time is recorded in [local-restore.json](evidence/database-recovery/local-restore.json); it excludes provisioning, role setup, API startup and DNS/TLS, so it is not an end-to-end recovery-time objective.

The API read the restored database using traffic_api, not the owner. Readiness, list and summary succeeded, returned five incidents, and retained demo provenance. A reader UPDATE failed with InsufficientPrivilege. The collector writer could update collection state but could not create tables or update incident IDs. The fresh restore database and temporary archive were removed after the checks. No live provider was called and no private resume archive was committed.

## Reproduce on a disposable local PostgreSQL 17 server

Install requirements-dev.txt and PostgreSQL 17 client tools. Set TEST_DATABASE_URL privately to a localhost database ending in _test, owned by a test role with CREATEDB/role-bootstrap privileges. It must contain disposable synthetic data only. The helper seeds that source and alters the test cluster's traffic_api/traffic_collector login credentials, so use a dedicated disposable test cluster, not a server shared with another app.

```sh
python -m scripts.verify_database_recovery --output test-artifacts/database-recovery.json
```

The helper refuses non-local hosts and database names without _test. Passwords remain in environment/libpq options and are not included in reports or subprocess argument lists. To inspect failures, use the fixed outcome code and client/server version checks. Do not paste DSNs or unredacted database logs into issues.

## Static and local security checks

| Control | Result | Scope |
| --- | --- | --- |
| API reader read/write isolation | Read succeeded, UPDATE rejected | Actual restored PostgreSQL |
| Collector writer grants | Allowed intended state UPDATE, denied DDL/incident UPDATE | Actual restored PostgreSQL |
| Non-root containers | Docker USER 10001 and Kubernetes runAsNonRoot | Static configuration; CI builds/run check |
| API Kubernetes token | automountServiceAccountToken false | Static accounts.yaml |
| Network isolation | Default deny plus explicit DNS/API/DB/collector allowances | Static NetworkPolicy review |
| Credentials | Secret references, ignored local .env, no source token in frontend | Static review and redaction tests |
| Input safety | Typed query validation and parameterized SQL | Unit/integration tests |
| Pool bounds | Six reader connections per API process, five-second checkout timeout | Implementation and DB tests |

## Remaining operator checks

The downloaded cloud backup was inspected previously, but it has not been restored into GKE here. Reactivate/recreate the project services, restore into a fresh isolated target first, bootstrap grants and compare counts before switching the shared application. Capture GKE DB restart persistence, runtime RBAC/NetworkPolicy checks and measured full-service recovery separately. Use docs/final-cloud-session.md.

One PostgreSQL instance remains a single point of availability failure. Multiple API replicas, node spreading and PDBs do not make the database highly available. The local restore proves the procedure on synthetic data, not a regional failover or recovery guarantee.
