# Bay Area Traffic Dashboard

**Alaa Alahmad · Cloud engineering & full-stack portfolio**

A Bay Area incident observatory built with Python, FastAPI and PostgreSQL, deployed on Google Kubernetes Engine. A globe-to-Bay map introduces reported incidents; a shared snapshot architecture keeps every API replica consistent without multiplying calls to the traffic provider.

[Try the dashboard](https://bay-traffic.34-55-172-0.sslip.io/) · [Architecture](docs/architecture.md) · [Measured performance](docs/performance.md) · [Operations](docs/runbook.md)

![Deployed dashboard showing incident filters, freshness and a linked map/list](docs/assets/dashboard.png)

*Recorded deployment screenshot. Incident counts and timestamps change as data is collected. The demonstration endpoint depends on the cloud deployment being kept running.*

## What I built

- **Interactive incident dashboard:** MapLibre globe introduction, streets/aerial layers, linked map and incident list, geographic/road/type/severity filters, mobile layout, reduced-motion support and 2D/list fallbacks.
- **Shared data pipeline:** one scheduled 511 collector validates and atomically publishes PostgreSQL snapshots; all stateless API replicas read the same active snapshot. Failed collection retains the previous valid data and exposes its age.
- **Kubernetes deployment:** separate API and collector images, GKE Standard, Artifact Registry, Traefik Ingress, cert-manager TLS, persistent PostgreSQL, probes, graceful shutdown, node spreading and CPU-based HPA.
- **Observability and verification:** Prometheus/Grafana dashboards, structured logs, GitHub Actions, PostgreSQL integration tests, browser checks, load generation and recorded recovery exercises.

## Evidence at a glance

| Check | Recorded result |
| --- | --- |
| Application verification | 41 passing Python tests; 86% combined line/branch coverage |
| Public replica sampling | 60 requests, zero failures, 30 responses from each of two API pods |
| Automatic scale-out | API replicas increased from 2 to 4 to 6 under load |
| 100-user load run | 125.76 requests/s; 150 ms client p95; 0.093% failures |
| 200-user load run | 191.76 requests/s; 580 ms client p95; 0.070% failures |
| Recovery retest | 120/120 sampled requests succeeded during the mitigated rolling restart |
| Isolated database recovery | PostgreSQL archive restored; snapshot/count/API and role checks passed |

These are bounded experiments, not production capacity guarantees. The load runs lasted approximately two minutes including ramp-up, with HPA enabled. Client DNS failures remain counted. The single PostgreSQL instance is a documented availability limit. [Methods and raw CSVs →](docs/performance.md)

![Recorded Grafana replica scale-out and resource metrics](docs/assets/grafana-scale-out.png)

## Architecture

```mermaid
flowchart TD
  U[Browser] --> I[HTTPS Ingress]
  I --> A[FastAPI replicas]
  A --> D[(PostgreSQL snapshots)]
  C[Scheduled collector] --> D
  P[511 traffic provider] --> C
```

The collector runs every two minutes with a shared rolling-hour request budget, retry cooldown and database lock. Browser requests read the stored snapshot; they do not call 511. HPA scales the API from two to six replicas using a 60% requested-CPU target. Prometheus scrapes application and Kubernetes metrics, while Grafana shows latency, errors, replica count and data freshness.

## Run locally

Python 3.12 or 3.13:

```sh
git clone https://github.com/4pi314/bay-area-traffic-dashboard.git
cd bay-area-traffic-dashboard
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --reload
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`.

Open [localhost:8000](http://127.0.0.1:8000) and [interactive API docs](http://127.0.0.1:8000/docs). The default mode uses clearly labelled synthetic fixtures and needs no token or database. Fixed fixture timestamps can display as stale. Map tiles/CDNs require internet; the incident list remains available as a fallback.

For the database-backed workflow, use [Compose and deployment instructions](docs/runbook.md). Copy `.env.example` to an ignored local `.env` and choose your own credentials. Cloud provisioning scripts can create billable resources; inspect their plans before applying them.

## Verify

```sh
python -m unittest discover -s tests -v
```

PostgreSQL tests require `TEST_DATABASE_URL` pointing to a disposable database whose name ends in `_test`; otherwise those tests skip. [GitHub Actions](.github/workflows/checks.yml) provisions PostgreSQL and checks coverage, restore/permissions, shell syntax, Kubernetes/Helm rendering, both container images and browser flows. The [recorded implementation CI run](https://github.com/4pi314/bay-area-traffic-dashboard/actions/runs/46515459864) passed.

## Explore the source

| Path | Responsibility |
| --- | --- |
| `app/` | API, repository integration and dashboard |
| `collector/` | Provider client, validation and normalization |
| `db/` | Schema, migrations, atomic publication and roles |
| `k8s/` | Workloads, HPA, networking and HTTPS configuration |
| `monitoring/` | Prometheus collection and Grafana dashboard |
| `loadtests/` | Guarded Locust workload and benchmark harness |
| `scripts/` | Deployment, distribution, recovery and evidence utilities |
| `tests/` | Application, database, collector and browser checks |

## Security, data and attribution

Provider tokens stay server-side. Local secrets and database archives are ignored; production credentials use Kubernetes Secret references. The API and collector use separate database roles, parameterized queries, bounded connections and non-root containers. Public Ingress routes exclude `/metrics`. Configuration and local role tests are documented separately from observed runtime behavior.

Data provided by [511.org](https://511.org/). Basemap attribution remains visible in the application. Synthetic fixtures are independently invented and labelled. Aerial imagery is historical and is separate from incident freshness. See [sources and data-use notes](docs/sources.md).

Developed and maintained by **Alaa Alahmad**. Originally delivered for **CS571(A), Cloud Computing Infrastructure, Fall 2026**, Professor Viraj Phanse. Original course coordination and Git history are retained; ongoing maintenance is managed by Alaa. AI-assisted development was human-directed and verified through the documented checks.
