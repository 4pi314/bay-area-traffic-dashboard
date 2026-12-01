# Architecture agreement

Status: implemented and demonstrated on GKE. The recorded deployment includes public trusted HTTPS, live 511 collection, shared PostgreSQL snapshots and HPA scale-out. See [performance evidence](performance.md) for measured scope.

## Request and data paths

Users access a DNS hostname over HTTPS. A Traefik Kubernetes Ingress controller terminates TLS using a cert-manager-managed Let's Encrypt certificate and routes through a Service to the FastAPI Deployment. The application serves both the static dashboard and API. Start at two API replicas and scale to six through CPU-based HPA (initial target 60% of requested CPU), subject to measured tuning. GKE Standard supplies GCE worker nodes; a separate GCE VM supports build/admin/load-testing work.

The collector runs as a Kubernetes CronJob every two minutes. It alone calls 511, normalizes and validates complete results, writes a new PostgreSQL snapshot, then atomically updates the active snapshot pointer. All API replicas read the shared active snapshot. Browser refreshes and replica count do not increase provider polling. Failed or partial collection preserves the previous valid snapshot, with data age visible to users.

## Deployment components

| Component | Workload / storage | Current implementation |
| --- | --- | --- |
| Dashboard and API | Stateless Deployment + Service + HPA | Running API replicas and HPA scale-out recorded |
| Collector | CronJob, Forbid overlapping executions plus database lock | Live collection and two-minute freshness resets recorded |
| PostgreSQL | Single StatefulSet + persistent volume, migration Job | Integration and role-isolation tests passed in CI |
| Ingress / certificates | Traefik Ingress and cert-manager / Let's Encrypt | Public trusted HTTPS and certificate readiness recorded |
| Metrics | Prometheus and Grafana, restricted access | Working Grafana screenshots and metrics recorded |
| Logs | Fixed collector JSON outcomes and Google Cloud Logging | Structured API/collector outcomes and earlier Cloud Logging evidence |
| Images | Versioned Docker images in Artifact Registry | CI-built images and Artifact Registry deployment recorded |

Use Artifact Registry in place of the assignment's retired Container Registry. Use maintained Traefik rather than the retired community ingress-nginx controller. Preserve the required Kubernetes Ingress demonstration. Sources are in sources.md.

## Data and reliability

Implemented tables: snapshots; incidents keyed by snapshot and source event; collection_state with active snapshot and latest collection outcome; request_attempts for shared rolling-hour quota accounting. Public IDs are SHA-256 hashes of source IDs with an ev- prefix. The database retains source IDs, optional source update times and validated geometry. The map point is the first coordinate of the source geometry, not a computed centroid. Missing severity remains unknown; generic incidents are not automatically classified as collisions.

The 511 default limit is 60 requests per 3,600 seconds per token. Use an application budget of 45 total attempts in any rolling hour, including retries and pages. Count attempts before sending, under shared coordination, and honor Retry-After. At one request per run, the two-minute schedule consumes roughly 30/hour; a response needing multiple pages may exhaust the budget sooner. Skip rather than exceed the budget and expose stale state. Developers sharing a token must coordinate manual calls too.

Retain fetch/source timestamps and mark snapshots stale after ten minutes. A failed poll is a collection failure, not an API process failure. Final live readiness checks the DB/schema and allows an initialized empty store; liveness only checks the process. Demonstrate rolling updates, pod recovery, resource requests/limits, node spreading and a PodDisruptionBudget. A single database remains a stated availability limitation, even with multiple API replicas. Document and test backup/restore.

## Security and scope

Keep the provider token server-side. Non-root application images and reader/writer bootstrap are implemented; RBAC and NetworkPolicies are supplied as cluster templates. The recorded deployment used a verified hostname and trusted certificate. The repository contains Kubernetes configuration but no automatically executed paid provisioning. The final deployment must verify these boundaries rather than assuming the YAML proves them.

Core scope: major-highway incidents, road works, closures, filters, source/freshness display and scalable deployment. Route optimization, reliable travel-time prediction and citywide sensor coverage are outside the agreed core scope. The demonstration does not establish a production availability guarantee.
