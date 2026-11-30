# API contract v0.2

Keep this contract stable while frontend, backend and collector work separately. Read endpoints never call 511 directly. DATA_MODE=demo uses in-memory synthetic fixtures; DATA_MODE=live uses PostgreSQL. The response mode describes the stored snapshot, so an explicitly seeded synthetic database remains labelled demo. A missing DB or missing completed snapshot returns 503, never fixture fallback.

## Common metadata

Every successful data response includes `meta`: `mode` (`demo` or `live`), `source` (display attribution), `snapshot_id` (string), `fetched_at` (timezone-aware ISO datetime), `stale` (boolean, age over ten minutes) and `collection_outcome` (latest collection outcome code). Demo never claims provider provenance. Version 0.2 adds the severe severity value to preserve the documented upstream category; this is reflected in the frontend and collector together.

## Endpoints

| Method/path | Behavior |
| --- | --- |
| GET / | Dashboard HTML |
| GET /api/incidents | `{meta, items, total, limit, offset}` |
| GET /api/incidents/{id} | `{meta, item}`; 404 when absent in active snapshot |
| GET /api/summary | `{meta, total, by_road, by_type, by_severity}` using same filters |
| GET /healthz | Process liveness; `{status:"ok"}` |
| GET /readyz | Demo explicitly says DB disconnected; database mode checks schema/tables and permits an initialized empty store |
| GET /docs | Generated interactive API specification |
| GET /metrics | Internal Prometheus endpoint, excluded from public Ingress routes |

List and summary filters: `road` (optional case-insensitive substring, max 80 characters), `type` (`collision`, `closure`, `construction`, `other`) and `severity` (`minor`, `moderate`, `major`, `severe`, `unknown`). List pagination uses `limit` (1–200, default 100) and `offset` (>=0, default 0), after filtering, in public-ID order. Invalid input returns 422; offset beyond results returns an empty list with the correct total.

An incident has `id` (URL-safe public string), `road`, `type`, `severity`, `headline`, nullable `latitude` and `longitude`, and nullable `source_updated_at`. Coordinates use WGS84 degrees; the collector validates supported source geometry and retains it in PostgreSQL while exposing its first coordinate as a representative map point. Unknown upstream severity maps to `unknown`. Authenticated provider compatibility still requires a real response check.

Example demo metadata:

```json
{"mode":"demo","source":"Synthetic course demo — not 511 data","snapshot_id":"synthetic-demo-v1","fetched_at":"2026-11-22T20:00:00Z","stale":true}
```

Read a single active snapshot consistently per request. For cross-request list/summary consistency, the final frontend should compare snapshot IDs and retry once when they differ, or the backend team can propose a combined endpoint. Current frontend requests only the list and uses its total.

## Instance and cache headers

Responses include non-secret X-Traffic-Pod and X-Traffic-Version identifiers for sampled Ingress distribution/version checks. X-Traffic-Version is unversioned unless configured. API responses use Cache-Control: no-store. No source token, connection string or raw query string is logged by these headers.

List and summary also accept optional bbox=west,south,east,north in WGS84 degrees. Bounds must be finite and ordered within valid longitude/latitude ranges; malformed bounds return 422. Geographic filtering happens before pagination. Summary adds by_road counts. API readers use a process-local bounded pool of at most six connections with a five-second checkout timeout.
