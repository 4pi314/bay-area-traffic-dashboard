# Course requirements and evidence checklist

Based on the supplied Group Project.pdf. All deployment items below remain open unless explicitly stated. This tracks evidence, not just installed tools.

| Requirement | Planned implementation / evidence | Status |
| --- | --- | --- |
| Python application | FastAPI + dashboard + API tests | API, container and browser smoke checks passed in CI |
| GCE virtualization | GCE build/admin VM and GKE Standard GCE worker nodes; VM setup evidence | Open |
| Docker | Non-root API/collector images, Dockerfiles, build/run record | Both builds and API container smoke passed in CI |
| Registry | Artifact Registry image digests; explain replacement of retired GCR | Open |
| GKE orchestration | Deployment and Service YAML; running workload evidence | Manifests rendered in CI; actual GKE validation open |
| Ingress load balancing | Traefik Kubernetes Ingress + Service, evidence across replicas | Open |
| Let's Encrypt TLS | DNS hostname, cert-manager certificate, HTTPS verification | Open |
| HPA | Requests/limits, metrics, 2–6 replicas, measured scale-out | Open |
| Database | PostgreSQL migrations, snapshot transactions, reader/writer roles | Real PostgreSQL integration tests passed; GKE persistence/restore open |
| Fault tolerance | Probes, rolling update, pod recovery and backup/restore evidence; stated DB limit | Open |
| Monitoring | Prometheus + Grafana CPU/memory/latency/replica/data-age dashboards | App metrics and chart/dashboard configuration supplied; cluster checks open |
| Logging | Structured logs in Cloud Logging, redaction verified | Open |
| Benchmarks | Locust 50/100/200; single/two/HPA comparisons and raw results | Open |
| Security | Non-root images, reader/writer roles, RBAC/NetworkPolicy templates | DB role isolation tested; cluster policy validation open |
| Automation | GitHub Actions tests, Docker builds and browser checks; optional CD / Cloud Build | CI passed; automated cloud deployment open |
| Final report | Architecture, manifests, measured performance, source evaluation and limitations | Open |
| Live in-class GCP demo | Rehearsed HTTPS app, HPA and dashboards | Open |

## Information literacy rubric

- 3.1 Determine needed information: document required provider fields, geographic coverage, freshness and performance metrics.
- 3.2 Access needed information: use the official 511 specification, cloud and Kubernetes docs; record links and access dates.
- 3.3 Evaluate critically: state upstream limits and missing fields, distinguish major-highway coverage from all streets, explain stale data and single-DB availability.
- 3.4 Use effectively: map verified fields into the API and dashboard; connect benchmark evidence to tuning decisions.
- 3.5 Use ethically/legally: review 511 terms before distributing samples, attribute 511 and OpenStreetMap, retain applicable software licenses and cite outside/AI-assisted contributions as required by course policy.

The separate independent HW5 requires five functional images collected from team projects and demonstrates Pods, labels/annotations, Deployments, DaemonSets, Jobs/CronJobs and scheduling. Do not count this starter as five completed images or as that individual's submitted lab.
