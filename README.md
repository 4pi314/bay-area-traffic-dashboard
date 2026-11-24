# Bay Area Traffic Dashboard

CS571 • Fall 2026 • Alaa Alahmad, Omar Darboe, Abdoulie E Bah, Mamadou Jallow

A cloud-native Bay Area traffic incident dashboard using FastAPI, PostgreSQL and 511 SF Bay. The course deployment targets GCE/GKE, Artifact Registry, Kubernetes Ingress with Let's Encrypt, autoscaling, monitoring and measured performance.

## Current implementation

- Dashboard with incident map/list, filters, source attribution and data freshness.
- API list/detail/summary endpoints, validation, pagination, health/readiness and Prometheus metrics.
- PostgreSQL migrations, atomic snapshots, explicit synthetic seeding and separate reader/writer role setup.
- HTTPS 511 collector: pagination validation, bounded retries, shared locking, rolling-hour request budget, persistent Retry-After cooldown and safe error output.
- API and collector Dockerfiles, local Compose setup, CI tests against real PostgreSQL and Docker builds.
- Reviewable GKE manifests, HPA, probes, PDB, NetworkPolicies, Ingress/TLS templates, monitoring dashboard and Locust workload.

**Current state:** live 511, public HTTPS, GKE images, Grafana/API logging, pod recovery and a 120/120 rolling-restart retest were verified before cloud billing was disabled. The cloud is currently off; see [status](docs/status.md) and [pause/resume](docs/pause-resume.md). Remaining work includes measured benchmarks/HPA, a versioned image rollout/rollback, database restore/security evidence, map cleanup, review/merge and report/slides. The single database remains an availability limitation.

## Start locally

Start with [the teammate setup guide](docs/team-start.md) for the database-backed local workflow and assigned tasks. Use Python 3.12 or 3.13 for the simple in-memory demo below. Until the stacked PRs are reviewed/merged, clone the cumulative branch:

```sh
git clone -b ops/pause-resume-handoff https://github.com/4pi314/bay-area-traffic-dashboard.git
cd bay-area-traffic-dashboard
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000 and http://127.0.0.1:8000/docs. Default demo mode needs no token or database. Map CDN/tile access needs internet; the incident list remains usable without it. Synthetic timestamps are fixed, so a stale label is expected.

```sh
python -m unittest discover -s tests -v
```

Real PostgreSQL tests require TEST_DATABASE_URL naming a disposable database ending in _test. They explicitly skip without it. GitHub Actions supplies that service. Follow [the runbook](docs/runbook.md) for Compose, controlled live collection and GKE preparation.

The current cumulative handoff is [PR #9](https://github.com/4pi314/bay-area-traffic-dashboard/pull/9). Local tasks and reviews can continue while GCP is off. Alaa coordinates reactivation; do not run provisioning/publishing scripts as part of initial setup.

## Collaboration and secrets

Read **AGENTS.md**, [team workflow](docs/team-workflow.md) and [API contract](docs/api-contract.md) before assigning AI-agent work. Claim a bounded task, use a separate branch/worktree and request teammate review.

- [Private repository](https://github.com/4pi314/bay-area-traffic-dashboard)
- [Foundation pull request](https://github.com/4pi314/bay-area-traffic-dashboard/pull/1)
- [Trello board](https://trello.com/b/Xdept39x/bay-area-traffic-dashboard-cs571)
- System design: November 23, 2026, 11:59pm Pacific; final group project: November 30, 2026, 9:00pm Pacific.
- Current personal GCP Project ID: project-779f06c2-8c83-42c2-adf (billing disabled). The earlier school project is separate.

Copy .env.example to an ignored .env locally. Never paste the 511 token into chats, GitHub, Trello, browser code or screenshots. Python entrypoints deliberately load local .env; container images do not contain it. Production configuration uses restricted Kubernetes Secrets and separate database roles.

Every member must understand and demonstrate their contribution. Keep actual evidence separate from targets. See [requirements](docs/requirements.md), [architecture](docs/architecture.md), [status](docs/status.md) and [sources](docs/sources.md). The separate independent five-image HW5 is not the same submission as this group project.
