# Architecture agreement

Status: proposed deployment architecture; the current runnable starter is synthetic-only.

## Request and data paths

Users access a DNS hostname over HTTPS. A Traefik Kubernetes Ingress controller terminates TLS using a cert-manager-managed Let's Encrypt certificate and routes through a Service to the FastAPI Deployment. The application serves both the static dashboard and API. Start at two API replicas and scale to six through CPU-based HPA (initial target 60% of requested CPU), subject to measured tuning. GKE Standard supplies GCE worker nodes; a separate GCE VM supports build/admin/load-testing work.

The collector runs as a Kubernetes CronJob every two minutes. It alone calls 511, normalizes and validates complete results, writes a new PostgreSQL snapshot, then atomically updates the active snapshot pointer. All API replicas read the shared active snapshot. Browser refreshes and replica count do not increase provider polling. Failed or partial collection preserves the previous valid snapshot, with data age visible to users.

## Deployment components

| Component | Planned workload / storage | Current implementation |
| --- | --- | --- |
| Dashboard and API | Stateless Deployment + Service + HPA | Local demo implemented |
| Collector | CronJob, Forbid overlapping executions plus database lock | To implement |
| PostgreSQL | Single StatefulSet + persistent volume, migration Job | To implement |
| Ingress / certificates | Traefik Ingress and cert-manager / Let's Encrypt | To implement |
| Metrics | Prometheus and Grafana, restricted access | To implement |
| Logs | Structured stdout and Google Cloud Logging | To implement |
| Images | Versioned Docker images in Artifact Registry | Dockerfile supplied, build unverified |

Use Artifact Registry in place of the assignment's retired Container Registry. Use maintained Traefik rather than the retired community ingress-nginx controller. Preserve the required Kubernetes Ingress demonstration. Sources are in sources.md.

## Data and reliability

Planned tables: snapshots; incidents keyed by snapshot and source event; collection_state with active snapshot and latest collection outcome; request_attempts for shared rolling-hour quota accounting. Schema implementation belongs to the database workstream. Public incident IDs must be URL-safe independently of provider IDs. Store source event IDs, optional source update times and validated GeoJSON. Missing source fields remain unknown, never inferred as measurements.

The 511 default limit is 60 requests per 3,600 seconds per token. Use an application budget of 45 total attempts in any rolling hour, including retries and pages. Count attempts before sending, under shared coordination, and honor Retry-After. At one request per run, the two-minute schedule consumes roughly 30/hour; a response needing multiple pages may exhaust the budget sooner. Skip rather than exceed the budget and expose stale state. Developers sharing a token must coordinate manual calls too.

Retain fetch/source timestamps and mark snapshots stale after ten minutes. A failed poll is a collection failure, not an API process failure. Final live readiness checks the DB/schema and allows an initialized empty store; liveness only checks the process. Demonstrate rolling updates, pod recovery, resource requests/limits, node spreading and a PodDisruptionBudget. A single database remains a stated availability limitation, even with multiple API replicas. Document and test backup/restore.

## Security and scope

Keep the provider token server-side. Use non-root application images, separate DB reader/writer roles, least-privilege RBAC, NetworkPolicies and restricted monitoring. TLS requires an actual hostname and DNS control. The starter contains no cluster manifests or paid provisioning automation yet. Build those after the image and live integration work is reviewable.

Core scope: major-highway incidents, road works, closures, filters, source/freshness display and scalable deployment. Route optimization, reliable travel-time prediction and citywide sensor coverage are outside the agreed core scope. No claim of 100% grading or production availability follows from this architecture alone.
