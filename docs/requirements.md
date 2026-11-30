# Requirements audit — November 30, 2026

Reviewed against the supplied Group Project.pdf, accepted proposal and submitted system design. Implementation completed by **Alaa Alahmad** in PR #11; original contributor names are retained. A percentage would hide the remaining high-value evidence, so this audit reports each requirement separately.

| Requirement | Evidence and current result | Remaining acceptance |
| --- | --- | --- |
| Python application and Docker | FastAPI API/collector, non-root images, PostgreSQL-backed tests; both images built in CI | Deploy new immutable images |
| GCE virtualization/tooling | Earlier operator evidence: admin VM and two GCE-backed GKE workers | Capture admin tooling/version evidence |
| Registry | Earlier Artifact Registry pushes; immutable digest deployment | Record final image digests; explain modern replacement for GCR |
| GKE Deployment/Service | Earlier two Ready workers and API replicas; current manifests render in CI | Revalidate after billing reactivation |
| Ingress / trusted TLS | Earlier Traefik/cert-manager public trusted HTTPS | Current address/certificate may need rebuilding |
| Load balancing | Multiple stateless replicas and X-Traffic-Pod attribution implemented | Run distribution helper and retain actual per-pod counts |
| HPA | CPU target 60%, 2–6 replicas configured | Observe scale-out AND scale-down under load |
| Performance | Safe Locust runner, 50/100/200 users, separate warm-up and ten-minute measurement; actual small local smoke only | Nine controlled GKE runs: one replica, two replicas and HPA; compare before/after tuning where justified |
| Fault recovery | Earlier pod replacement: 90/90 HTTP 200; initial restart: 89/90; improved restart: 120/120 | New-version rollout/rollback with concurrent monitor; DB restart persistence |
| PostgreSQL recovery | Actual isolated PostgreSQL 17 archive restored; snapshot/data matched, role grants and restored API checked | Restore private cloud backup in isolated target; record real recovery time |
| Monitoring/logging | Earlier Grafana and Cloud Logging screenshots; custom metrics and new redacted JSON API logs | Deploy current dashboard; verify collector logs, metrics and zero-error display |
| Security | Non-root containers, reader/writer grants tested, Secrets excluded from source, policies/RBAC supplied | Runtime RBAC/NetworkPolicy and public /metrics denial checks |
| Dashboard / proposal UX | Globe-to-Bay introduction, map/list selection, road/type/severity/area filters, summary and freshness; mobile and fallback browser tests pass | Human check real tile providers on deployed site |
| Submitted API design | Server bbox filtering, by_road summary and bounded DB pool implemented/tested | Deployed contract smoke check |
| Automated verification | 41 Python tests, 86% combined line/branch coverage; real PostgreSQL, browser WebGL/fallback checks | Final CI on latest commit; 80% gate is an engineering choice, not a professor threshold |
| Final report and presentation | Report draft and editable ten-slide deck prepared | Insert cloud measurements; rehearse, review and submit |
| Live classroom GCP demonstration | Prior deployment evidence exists; cloud billing remains disabled | Reactivate and demonstrate live; screenshots alone do not satisfy delivery |

## Information literacy rubric (PLO 3.1–3.5)

| Criterion | Project evidence |
| --- | --- |
| Determine needed information | Incident road, type, severity, position and timestamps; freshness, p95 latency, throughput and error rate |
| Access information | Official 511, Kubernetes, Google Cloud, cert-manager and map-provider documentation in sources.md |
| Evaluate critically | Nine-county major-highway incident coverage; unknown severity preserved; no invented road-speed layer; historical aerial imagery; single DB limitation |
| Use effectively | Validate/deduplicate snapshots; fail safely; filter/map verified fields; evaluate tuning using measured results |
| Ethical/legal use | Provider acknowledgement, map attribution, bounded requests, synthetic load-test data, no tokens in source, explicit AI assistance and truthful contribution record |

The separate five-image HW5 is not the group-project deliverable. DaemonSet/Job/CronJob evidence can be captured from the monitoring and collector workloads, but five independent student images have not been fabricated or claimed.

## Verdict

The implementation covers the planned architecture and the newly identified design gaps. **Submission acceptance is still pending**: measured GKE performance/autoscaling, runtime security/distribution/recovery checks, final report results and the in-class demo. Follow [the single-session operator guide](final-cloud-session.md). Billing has not been re-enabled by this work.
