# Team workflow and first session

## Four workstreams, owners to be agreed

The foundation PR already implements the API, collector, PostgreSQL integration and deployment templates. Review the current status before assigning work; do not rebuild these independently. Remaining work includes live provider verification, GCP deployment, visual/map improvements, cluster validation, benchmarks and evidence/report preparation. Each contributor should take a bounded remaining task and own its documentation.

| Workstream | Main files | Delivers |
| --- | --- | --- |
| Frontend | app/static/ | Map, filters, list, freshness and error/empty states |
| Backend/database | app/main.py, app/models.py, app/repository.py, db/ | Stable API, migrations, snapshot reads, readiness |
| Collector/data | collector/ | 511 integration, normalization, safe snapshot writes and quota control |
| Cloud/observability | Dockerfile, k8s/, monitoring/, loadtests/, .github/ | GCE/GKE, Ingress/TLS, HPA, metrics, logs and benchmarks |

Cloud work is substantial. Other contributors should help with tests and report evidence once their integration is stable. Names are not automatically assigned; Alaa and the team decide together. All members contribute documentation for their own work.

## GitHub and Trello

The private GitHub repository is https://github.com/4pi314/bay-area-traffic-dashboard and the foundation is in pull request #1. Invite teammates using their confirmed GitHub usernames. Do not confuse a GitHub username with a Trello account; add Trello board members separately using confirmed identities.

Use Trello for task status: Start here, Ready, In progress, Review, Done. GitHub is the source of truth for code, interfaces, reviews and documentation. A card is done only after its PR is merged and its acceptance evidence is recorded. Avoid duplicating task state across another planning tool.

```sh
git clone REPOSITORY_URL
cd bay-area-traffic-dashboard
git switch -c feat/short-task-name
# Work, run checks and review your diff before staging explicit paths.
git add PATHS_YOU_CHANGED
git commit -m "Describe the behavior added"
git push -u origin feat/short-task-name
```

Open a pull request and request one teammate review. Bring the latest main into your branch before handoff; resolve overlap with the file owner. Do not let multiple AI agents modify the same branch or checkout simultaneously. Give each agent its own branch/worktree and a bounded folder scope.

## Prompt for each member's AI agent

> Read AGENTS.md, README.md, docs/architecture.md and docs/api-contract.md. My task is [Trello card URL]; my agreed file scope is [paths]. Inspect the current branch and preserve existing changes. Implement this task on a separate branch, coordinating any shared contract or dependency changes before editing them. Run relevant tests. Summarize changed files, validation results, limitations and next steps. Do not expose credentials, deploy paid resources or merge without human authorization.

## Today and tomorrow

1. Review the prepared system design and submit it by November 23, 11:59pm Pacific.
2. Create the private repository and add the starter; confirm all four can run the demo.
3. Agree workstream owners and claim cards.
4. Verify the received 511 token locally with one controlled, redacted request after checking the current technical specification. Do not have four agents simultaneously polling with the shared token.
5. Agree a checkpoint after schema/API integration, then proceed to Docker and GKE. Core deployment/monitoring/benchmarks come before optional extra features.

## PR handoff checklist

Record task link, changed paths, interface/schema effects, test commands with actual results, how to run the change, limitations and next owner. Include screenshots only after checking for secrets. Keep source attribution and raw benchmark evidence. Do not mark course requirements achieved from local tests alone.
