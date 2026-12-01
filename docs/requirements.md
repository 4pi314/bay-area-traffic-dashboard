# Delivered project and evidence map

Originally delivered for CS571(A), Cloud Computing Infrastructure, Fall 2026, Professor Viraj Phanse. Alaa Alahmad confirmed final presentation and submission complete.

| Area | Implementation and recorded evidence |
| --- | --- |
| Application | Python/FastAPI, PostgreSQL snapshots, responsive globe/map/list frontend |
| Containers | API and collector Dockerfiles; CI builds and deployed immutable images |
| Kubernetes | GKE Standard Deployment/Service, StatefulSet/PVC, migration Job, collector CronJob |
| Public access | Traefik Ingress, trusted TLS, public incident/summary responses |
| Distribution | 60 successful sampled requests, 30 per API pod |
| Autoscaling | CPU HPA 2–6; scale-out to 4 and then 6 recorded |
| Performance | Actual short 50/100/200-user runs with raw CSVs and failure counts |
| Observability | Prometheus/Grafana request, latency, error, freshness and resource metrics |
| Recovery | Sampled pod/restart exercises and isolated synthetic PostgreSQL restore |
| Security | Separate DB roles tested; non-root images, Secret references and NetworkPolicies configured |
| Automation | GitHub Actions, Docker builds, collector scheduling and HPA |
| Documentation | Architecture, API contract, runbook, technical report and measured results |

See [performance](performance.md) for experimental scope and [database recovery](database-recovery.md) for local versus runtime checks. The single database remains an availability limitation; deployment configuration alone is not proof of every runtime boundary.
