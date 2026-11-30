# Bay Area Traffic Dashboard — project report draft

CS571 Cloud Computing Infrastructure · Fall 2026  
Team: Alaa Alahmad, Omar Darboe, Abdoulie E Bah, Mamadou Jallow  
Updated November 30, 2026 · **Cloud results and final rehearsal pending**

## Problem and scope

The application presents reported Bay Area road incidents, closures and construction from 511 SF Bay through a searchable map and API. It is an incident-reporting dashboard, not a complete traffic-speed or navigation service. Coverage follows the upstream major-highway feed across the nine-county region. Severity may legitimately be unknown.

## Architecture and deployment

A browser uses same-origin FastAPI endpoints behind Traefik Ingress and cert-manager Let's Encrypt TLS. Stateless API replicas read an active snapshot in PostgreSQL through a bounded six-connection pool per process. An independent Kubernetes CronJob collects 511 data every two minutes. Advisory locking, persistent request accounting and atomic publication prevent duplicate collectors or partial snapshots. PostgreSQL is a single StatefulSet with persistent storage; this is the principal availability limitation.

GKE Standard uses two e2-standard-2 GCE workers in us-central1-a. A separate e2-small administrative/tooling VM supports operational tasks and proposed load generation. API and collector images are built with Docker and stored in Artifact Registry; this is the supported replacement for the course's older GCR terminology. HPA requests 2–6 API replicas with a 60% CPU target. Metrics Server supports HPA; Prometheus/Grafana provide application and infrastructure dashboards, and container logs are ingested by Cloud Logging. There is no automatic cloud deployment from CI.

## Data and correctness

The collector accepts only validated HTTPS pagination on the provider host, applies bounded retries and persists Retry-After cooldowns. Its rolling-hour budget is 45 outbound attempts including pages and retries, below the documented default provider limit of 60 per 3,600 seconds. Large multi-page feeds can consume that budget sooner than a two-minute schedule suggests. The previous valid snapshot survives collection failure. The API exposes collection outcome, source, fetched timestamp, snapshot ID and stale status. Ten minutes is the planned freshness threshold.

The list API supports pagination and road/type/severity/bounding-box filters; summaries include road/type/severity counts. Unknown upstream values remain explicit. Synthetic fixtures are labelled demo and are used for repeatable tests and load generation. Browser refreshes read cached application data and never invoke 511 directly.

## Frontend

The redesigned responsive interface includes a skippable Earth-to-Bay camera introduction, road shortcuts, map-area filtering, incident details and linked markers. Reduced-motion preference skips the animation. MapLibre provides the WebGL globe; Leaflet provides a 2D fallback, and a readable incident list remains if map libraries cannot load. Streets use OpenStreetMap and aerial imagery uses Esri World Imagery with attribution. Historical imagery does not indicate traffic freshness. Real tile availability must be checked on deployment; deterministic CI substitutes test tiles and never bulk-loads public tile services.

## Reliability and security

Readiness checks database/schema availability while liveness checks the API process. Deployment updates use maxUnavailable 0 and maxSurge 1, stable readiness, per-revision hostname spread, a 15-second preStop delay and a 45-second termination budget. The two-worker spread configuration needs both workers to remain schedulable. A startup probe allows initialization without early liveness restarts.

API and collector run as non-root. Reader and collector roles are separate; restore tests verify reader mutation denial and restricted writer grants. Kubernetes Secrets are not exported into the repository. Requests use validated parameters and parameterized SQL. Redacted structured API logs record route templates, status and duration without tokens, raw queries or bodies. NetworkPolicy/RBAC configuration and non-public metrics paths require final runtime verification.

## Verification and evidence

| Check | Actual outcome | Qualification |
| --- | --- | --- |
| Python tests | 41 passed with PostgreSQL 17.12 | Combined line/branch coverage 86%; chosen CI minimum 80% |
| Browser smoke | Passed | Real headless WebGL; fallback, reduced motion, filters, area, selection, refresh retention and mobile overflow; mocked raster tiles |
| Isolated DB restore | Passed | Archive restored to a separate disposable DB; snapshots, incidents, active ID, grants and API verified |
| Single pod recovery | 90/90 sampled requests HTTP 200 | Earlier operator-supplied evidence |
| Initial rolling restart | 89/90 HTTP 200; one timeout | Cause not proven; retained rather than concealed |
| Mitigated restart retest | 120/120 successful samples | Earlier operator CSV, 2026-11-23 06:41:28–06:43:51 UTC |
| Small local Locust smoke | Passed; raw CSV retained | Two users, five measured seconds; not a GKE performance result |
| Docker/manifest checks | Passed in CI before final browser timing fix | Confirm latest PR check before acceptance |

A successful sampled test does not establish a formal uptime guarantee. The isolated restore's short pg_restore duration excludes provisioning, credentials, application startup and DNS; it is not a cloud recovery-time objective.

## Performance evaluation — results to fill from Cloud Shell

Use a controlled synthetic PostgreSQL snapshot; suspend the provider collector and preserve the live backup. Run from a separate GCE generator where possible. Separate at least 60 seconds warm-up from each ten-minute measured run. Capture immutable image, dataset ID, generator configuration, raw Locust CSVs and simultaneous HPA/CPU/replica samples.

| Configuration | Concurrent users | Measured duration | Throughput / p95 / errors | Scaling evidence |
| --- | --- | --- | --- | --- |
| Fixed one API replica | 50, 100, 200 | 600 seconds each | Pending actual GKE run | Not applicable |
| Fixed two API replicas | 50, 100, 200 | 600 seconds each | Pending actual GKE run | Per-pod distribution pending |
| HPA 2–6 replicas | 50, 100, 200 | 600 seconds each | Pending actual GKE run | Scale-out/scale-down pending |

The proposal targets p95 below 500 ms and error rate below 1% at 100 users. These are targets, not achieved results. A configured HPA does not establish that load reached the CPU threshold. Record before/after tuning with the same workload and explain any differences in dataset, generator or environment.

## Information literacy, sources and attribution

The information-literacy mapping is recorded in requirements.md. Primary sources and dated design decisions are in sources.md. 511 supplies incident data, OpenStreetMap supplies street tiles and Esri supplies aerial imagery. The application retains visible attribution, limits provider requests and excludes provider/tile hosts from benchmark targets. No raw token or private database backup is included in the report or repository.

Original task assignments remain in GitHub/Trello. Alaa Alahmad completed the November 30 frontend, API design alignment, test coverage expansion, isolated recovery/security verification, benchmark/operator tooling and report/presentation preparation with AI assistance. Original assignee names do not imply those individuals authored this new work. Earlier team contributions should be credited only where supported by commits or agreed records. All presenters must understand the implementation and comply with the professor's AI disclosure policy.

## Cost control and limitations

Project billing was unlinked after the earlier demo; reactivation may require rebuilding resources. VM stopping alone would not remove all GKE, storage, address and load-balancer charges. No billing or cloud deployment was performed during the November 30 implementation. Backup and cost review precede reactivation. The single database, upstream availability/coverage, third-party map services and node capacity limit availability and scaling.

## Submission checklist

Follow final-cloud-session.md, insert real measurements and runtime evidence above, update slides, rehearse the live demo, review the cumulative PR and submit the report/code/presentation through the required course channel. Until those steps occur, this report remains a draft rather than a claim of full project acceptance.
