# Course requirements and evidence checklist

Based on the supplied Group Project.pdf. Updated November 22, 2026, Pacific, using operator-supplied evidence and CI. This tracks evidence, not just installed tools. The core-build estimate of roughly 80% is a planning judgment, not a graded or weighted completion score.

| Requirement | Planned implementation / evidence | Status |
| --- | --- | --- |
| Python application | FastAPI + dashboard + API tests | Implemented; API, database/container and browser checks passed in CI |
| GCE virtualization | GCE build/admin VM and GKE Standard GCE worker nodes; VM setup evidence | Admin VM creation and GKE GCE workers verified by operator; explicit admin-VM tooling evidence pending |
| Docker | Non-root API/collector images, Dockerfiles, build/run record | Both images built/pushed and API container tested; teammate clean-clone integrated run pending |
| Registry | Artifact Registry image digests; explain replacement of retired GCR | API/collector pushes and current API digest verified in operator output |
| GKE orchestration | Deployment and Service YAML; running workload evidence | Two Ready workers and running database/API workloads verified; improved replicas on separate workers |
| Ingress load balancing | Traefik Kubernetes Ingress + Service, evidence across replicas | Public routing works; requests-to-multiple-replicas evidence still pending |
| Let's Encrypt TLS | DNS hostname, cert-manager certificate, HTTPS verification | Staging/production issuance and trusted public HTTPS verified by operator |
| HPA | Requests/limits, metrics, 2–6 replicas, measured scale-out | 2–6 replica object and CPU metrics verified; load-triggered scale-out/scale-down not yet measured |
| Database | PostgreSQL migrations, snapshot transactions, reader/writer roles | Schema/transaction/role CI checks, live shared DB and off-cloud backup export verified; isolated restore pending |
| Fault tolerance | Probes, rolling update, pod recovery and backup/restore evidence; stated DB limit | Single-pod recovery 90/90 sampled HTTP 200; improved restart 120 successes / 0 failures; new-image update/rollback and DB restore pending |
| Monitoring | Prometheus + Grafana CPU/memory/latency/replica/data-age dashboards | Working Grafana metrics/screenshots verified; deploy/verify zero-error fallback and retain evidence |
| Logging | Structured logs in Cloud Logging, redaction verified | API Cloud Logging verified; collector outcome evidence pending |
| Benchmarks | Locust 50/100/200; single/two/HPA comparisons and raw results | Pending; BJ owns one/two/HPA baselines and 50/100/200-user runs |
| Security | Non-root images, reader/writer roles, RBAC/NetworkPolicy templates | Non-root images and DB role isolation verified in CI; cluster RBAC/NetworkPolicy/public-path checks pending |
| Automation | GitHub Actions tests, Docker builds and browser checks; optional CD / Cloud Build | CI and manual Cloud Build verified; continuous cloud deployment remains optional/unimplemented |
| Final report | Architecture, manifests, measured performance, source evaluation and limitations | Pending completion with measured results, sources, contributions and limitations |
| Live in-class GCP demo | Rehearsed HTTPS app, HPA and dashboards | Pending group rehearsal and classroom delivery; reactivation required after requested billing stop |

## Information literacy rubric

- 3.1 Determine needed information: document required provider fields, geographic coverage, freshness and performance metrics.
- 3.2 Access needed information: use the official 511 specification, cloud and Kubernetes docs; record links and access dates.
- 3.3 Evaluate critically: state upstream limits and missing fields, distinguish major-highway coverage from all streets, explain stale data and single-DB availability.
- 3.4 Use effectively: map verified fields into the API and dashboard; connect benchmark evidence to tuning decisions.
- 3.5 Use ethically/legally: review 511 terms before distributing samples, attribute 511 and OpenStreetMap, retain applicable software licenses and cite outside/AI-assisted contributions as required by course policy.

The separate independent HW5 requires five functional images collected from team projects and demonstrates Pods, labels/annotations, Deployments, DaemonSets, Jobs/CronJobs and scheduling. Do not count this starter as five completed images or as that individual's submitted lab.

## Requested cloud pause

Alaa supplied a downloaded backup and confirmed billingEnabled false. The archive's expected files/header and all 120 successful retest rows were inspected; database restoration and service reactivation remain pending. Follow [pause and resume](pause-resume.md); do not delete the project or assume resource preservation after disabling billing. Local work and reviews can continue while the endpoint is offline.
