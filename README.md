# Bay Area Traffic Dashboard

CS571 • Fall 2026 • Alaa Alahmad, Omar Darboe, Abdoulie E Bah, Mamadou Jallow

A cloud-native traffic incident dashboard for the San Francisco Bay Area. The planned live source is 511 SF Bay traffic events. The course focus is a reproducible Docker/GKE deployment, Ingress/TLS, autoscaling, fault recovery, monitoring and measured performance.

## Current status — starter, not the completed submission

Working: FastAPI incident endpoints, validated filters and pagination, synthetic incident fixtures, responsive list/map interface, explicit data provenance, health endpoints and automated API tests. A Dockerfile and GitHub Actions test workflow are included.

Still required: authenticated 511 verification, collector, PostgreSQL integration, GCE/GKE infrastructure, TLS, HPA, observability, benchmarks and final report. No cloud resources have been created. Docker builds have not been verified in the preparation environment. `DATA_MODE=live` deliberately returns unavailable until the real data integration is implemented; it never silently serves demo data.

## Run locally

Use Python 3.12 or 3.13. From this folder:

```sh
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell instead: .venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000 and http://127.0.0.1:8000/docs. The demo needs no token. Leaflet and map tiles require internet access; the incident list still works if the map cannot load. The fixture timestamp is intentionally fixed, so the demo can correctly display stale data.

```sh
python -m unittest discover -s tests -v
```

Optional Docker build, to verify on a machine with Docker:

```sh
docker build -t bay-traffic:starter .
docker run --rm -p 8000:8000 bay-traffic:starter
```

## Work together

Read **AGENTS.md** before giving this project to an AI agent. Claim a Trello card, create a branch, work in the agreed folder and open a reviewed pull request. The team decides owners; names are not assigned automatically.

- Board: https://trello.com/b/Xdept39x/bay-area-traffic-dashboard-cs571
- System design deadline: November 23, 2026, 11:59pm Pacific.
- Final group project deadline: November 30, 2026, 9:00pm Pacific.
- Private repository: https://github.com/4pi314/bay-area-traffic-dashboard
- Begin with [team workflow](docs/team-workflow.md), [API contract](docs/api-contract.md), [architecture](docs/architecture.md) and [requirements checklist](docs/requirements.md).

## Secrets

Never commit the 511 token. Copy `.env.example` to `.env` only when implementing the collector; `.env` is ignored. This starter reads process environment variables and does not automatically load `.env`. The collector owner must implement deliberate configuration loading and test redaction. Do not place the token in browser JavaScript, API responses, screenshots, HTTP access logs or Trello cards. Cloud deployments will use Kubernetes Secrets with restricted access.

## Academic integrity and evidence

Every member must understand and be able to demonstrate their work, including AI-assisted changes. Keep sources, test commands, results and limitations in the PR and documentation. Do not invent live data, deployment screenshots or benchmark results. The separate independent Kubernetes HW5 has its own five-image requirement; this repository does not claim that the group project requires five application microservices.
