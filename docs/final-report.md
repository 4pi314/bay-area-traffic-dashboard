# Bay Area Traffic Dashboard

Project Report

CS571(A) - Cloud Computing Infrastructure
Fall 2026 | Professor Viraj Phanse
Implementation and ongoing maintenance: Alaa Alahmad
November 30, 2026

## 1. Project overview

The Bay Area Traffic Dashboard displays reported road incidents, construction and closures from 511 SF Bay. Users explore a map, select incident details and filter by road, event type, severity and map area. Source acknowledgement, collection time and data freshness appear in the interface. The public application is https://bay-traffic.34-55-172-0.sslip.io/.

## 2. Architecture and Kubernetes deployment

A browser connects over HTTPS through Traefik Ingress and a Kubernetes Service to stateless FastAPI replicas. API replicas share an active snapshot in PostgreSQL. A separate collector obtains and validates provider data, then publishes complete snapshots atomically. Docker images reside in Artifact Registry. The GKE deployment uses two e2-standard-2 workers in us-central1-a.

| Component | Implementation |
| --- | --- |
| API | FastAPI Deployment, Service, probes and bounded six-connection reader pool per process |
| Database | PostgreSQL StatefulSet and bound 5 GiB persistent volume |
| Collection | CronJob every two minutes, shared lock, request budget and atomic snapshot publication |
| Schema setup | Kubernetes Job using the migration entrypoint |
| Public access | Traefik Ingress, DNS and cert-manager TLS certificate |
| Autoscaling | CPU HPA, 60% requested-CPU target, 2-6 replicas |
| Monitoring | Prometheus, Grafana, node-exporter DaemonSet and Cloud Logging |

The deployment definitions are included in k8s/.

## 3. Data collection and dashboard

The collector applies HTTPS host validation, bounded retries, pagination checks and a shared rolling-hour budget of 45 outbound attempts. Snapshot publication is transactional. Previous valid data remains available after a collection failure, and the API exposes its timestamp and stale status. Browser refreshes read the application snapshot. The frontend includes a skippable globe-to-Bay introduction, reduced-motion handling, a 2D fallback and an incident list. OpenStreetMap and Esri imagery retain attribution. Incident metadata identifies 511 as its source; unknown upstream severity remains explicit.

## 4. Verification and recovery evidence

| Check | Recorded result |
| --- | --- |
| Python verification | 41 passing tests with real PostgreSQL; 86% combined line/branch coverage |
| Browser verification | WebGL, fallback, reduced motion, filters, area selection, refresh retention and mobile layout checks |
| Database restore | Isolated PostgreSQL archive restored; counts, active snapshot, API reads and role grants checked |
| Public load distribution | 60 successful responses, split 30 per API replica, zero missing pod identities |
| Single-pod replacement | 90/90 sampled requests returned HTTP 200 |
| Initial rolling restart | 89/90 successful samples, with one timeout |
| Restart after configuration improvements | 120/120 successful sampled requests |
| HPA scale-out | Events record scale-out to four and then six replicas |

Deployment settings include maxUnavailable 0, maxSurge 1, stable readiness, per-revision hostname spread, a 15-second preStop delay and a 45-second shutdown budget. The included recovery CSVs retain both the initial run and the retest. The database restore exercise used a disposable local PostgreSQL database and synthetic data. It checked reader mutation denial and restricted collector grants.

## 5. Performance benchmarking

Locust 2.43.3 ran from Cloud Shell against the public HTTPS API. Each run lasted approximately two minutes including ramp-up, at 50, 100 and 200 concurrent users. HPA was enabled and the live collector continued its regular schedule. The request task mix was incident list, filtered list and summary in a 4:2:1 ratio, with 0.2-1.0 second user wait time. Load-test requests targeted the application API.

| Users | Requests | Failures | Failure rate | Requests/s | Mean ms | p95 ms |
| --- | --- | --- | --- | --- | --- | --- |
| 50 | 8,355 | 7 | 0.084% | 70.66 | 81.08 | 94 |
| 100 | 15,002 | 14 | 0.093% | 125.76 | 164.81 | 150 |
| 200 | 22,887 | 16 | 0.070% | 191.76 | 359.13 | 580 |

Statistics come from the Aggregated rows of the supplied CSVs. CSV snapshots and final console totals can differ slightly because CSV writes are periodic. The same exported CSV basis is used throughout this report. Raw CSVs, request histories and failure details are included in docs/evidence/performance/gke-20261201/.

The 100-user run recorded p95 of 150 ms and 0.093% failures, within the proposed 500 ms and 1% thresholds for that run. At 200 users, throughput reached 191.76 requests/s and p95 rose to 580 ms. All recorded failures in the failure CSVs are DNS resolution errors (gaierror -2/-3), included in the end-to-end failure rate. Some requests incurred long delays, with recorded maximum times around 15-35 seconds.

HPA scaled the API from two to four and then six replicas. The supplied final HPA observation shows six current and desired replicas, 314% CPU utilization relative to requests against a 60% target, and ScalingLimited=True at the configured maximum. These measurements describe the submitted test windows and environment.

## 6. Monitoring, security and automation

Grafana records API request rates, histogram latency, server errors, snapshot age, available replicas, CPU, memory and storage connectivity. The screenshots show scale-out to six replicas, increased resource use under demand and storage connectivity at 1. The server 5xx graph displays zero during the illustrated window. Client DNS failures remain visible in Locust because they occur outside the server's HTTP error counter.

The implementation includes non-root container settings, Kubernetes Secret references, typed input validation, parameterized SQL, separate PostgreSQL reader/collector roles, bounded connection pools and redacted request logs. NetworkPolicy and service-account definitions are included as configuration. The isolated PostgreSQL checks verify read/write separation and denied operations. Automation includes the collector schedule, HPA, health probes and GitHub Actions test/build checks.

## 7. Code and documentation

The repository contains the Python API, collector, database code, frontend, Dockerfiles, Kubernetes manifests, monitoring configurations, load-test tools and tests. The CI workflow is .github/workflows/checks.yml. Setup instructions are in README.md. Architecture, API contract, operational instructions and sources are in docs/.

Repository: https://github.com/4pi314/bay-area-traffic-dashboard
Implementation branch: feat/alaa-final-readiness
Pull request: https://github.com/4pi314/bay-area-traffic-dashboard/pull/11
Recorded CI run: https://github.com/4pi314/bay-area-traffic-dashboard/actions/runs/46515459864

Alaa Alahmad developed and verified the implementation, with AI assistance during development and documentation. The original course coordination and commit history are retained.

## 8. Evidence and data attribution

Measured CSVs and replica samples are under docs/evidence/performance/gke-20261201/. Screenshots are under docs/assets/. Earlier recovery and isolated database-restore records are under docs/evidence/. Data acknowledgement credits 511.org; OpenStreetMap supplies street tiles and Esri World Imagery supplies aerial imagery. References are in docs/sources.md.

The load runs were short, HPA-enabled experiments including ramp-up. They do not prove sustained capacity, a controlled fixed-replica comparison or scale-down behavior. A single PostgreSQL instance remains an availability limitation.
