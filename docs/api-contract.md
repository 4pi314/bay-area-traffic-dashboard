# API contract v0.1

Keep this contract stable while frontend, backend and collector work separately. Read endpoints never call 511 directly. Until DB integration lands, only demo mode works. Live mode returns 503 deliberately.

## Common metadata

Every successful data response includes `meta`: `mode` (`demo` or `live`), `source` (display attribution), `snapshot_id` (string), `fetched_at` (timezone-aware ISO datetime) and `stale` (boolean, age over ten minutes). Demo uses a fixed synthetic snapshot and never claims provider provenance. Future live responses may add collection outcome fields without removing current fields.

## Endpoints

| Method/path | Behavior |
| --- | --- |
| GET / | Dashboard HTML |
| GET /api/incidents | `{meta, items, total, limit, offset}` |
| GET /api/incidents/{id} | `{meta, item}`; 404 when absent in active snapshot |
| GET /api/summary | `{meta, total, by_type, by_severity}` using same filters |
| GET /healthz | Process liveness; `{status:"ok"}` |
| GET /readyz | Demo ready explicitly says DB disconnected; final live readiness checks DB/schema |
| GET /docs | Generated interactive API specification |
| GET /metrics | Planned internal endpoint; not implemented or exposed by this starter |

List and summary filters: `road` (optional case-insensitive substring, max 80 characters), `type` (`collision`, `closure`, `construction`, `other`) and `severity` (`minor`, `moderate`, `major`, `unknown`). List pagination uses `limit` (1–200, default 100) and `offset` (>=0, default 0), after filtering, in public-ID order. Invalid input returns 422; offset beyond results returns an empty list with the correct total.

An incident has `id` (URL-safe public string), `road`, `type`, `severity`, `headline`, nullable `latitude` and `longitude`, and nullable `source_updated_at`. Coordinates use WGS84 degrees and are not required when unavailable. The final collector may retain full source geometry in PostgreSQL while exposing a representative map point; explain that transformation. Unknown upstream severity maps to `unknown`; normalization must be documented against verified source fields.

Example demo metadata:

```json
{"mode":"demo","source":"Synthetic course demo — not 511 data","snapshot_id":"synthetic-demo-v1","fetched_at":"2026-11-22T20:00:00Z","stale":true}
```

Read a single active snapshot consistently per request. For cross-request list/summary consistency, the final frontend should compare snapshot IDs and retry once when they differ, or the backend team can propose a combined endpoint. Current frontend requests only the list and uses its total.
