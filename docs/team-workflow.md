# Team workflow and first session

## Workstreams and scoped ownership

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

Use Trello for task status: Start here, Ready, In progress, Review, Done. GitHub is the source of truth for code, interfaces, reviews and documentation. Mark a verified milestone Done only when its scoped acceptance evidence is recorded. Keep incomplete checks on open parent/follow-up cards and state code review/merge separately. Code merges still require a teammate review; a Done evidence milestone does not mean its code PR is merged. Avoid duplicating task state across another planning tool.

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

## Confirmed ownership update — November 23, 2026

| Person | Confirmed account | Task |
| --- | --- | --- |
| Alaa | GitHub 4pi314; Trello @alaaalahmad1 | Deployment coordination, cloud pause/resumption and integration |
| BJ | GitHub mbj1994; Trello @mamadoubjallow | Performance benchmarks and HPA evidence, issue #2 |
| Abdoulie E Bah | GitHub Studentaiuwa-hue; Trello @abah27 | Isolated database restore and security-verification evidence, issue #10 |
| Omar | Account/ownership still to be confirmed | Report/slides and remaining shared tasks to agree with Alaa |

Abdoulie's board membership is confirmed. Alaa authorized his GitHub invitation, which has not been sent because the browser requires account re-verification and its passkey attempt failed. The GitHub issue is created but not mechanically assigned yet. The Trello card names him as owner; member-badge assignment is pending because the connector does not expose it and the browser needs Trello sign-in. Do not describe these access/assignment steps as completed until verified.

Task: https://github.com/4pi314/bay-area-traffic-dashboard/issues/10
Trello: https://trello.com/c/kGKB1MKB/23-abdoulie-database-restore-and-security-verification

He can prepare and run the documented local Docker/PostgreSQL recovery exercise once repository access is available. Start from the cumulative ops/pause-resume-handoff branch (PR #9) until merges are coordinated. Use test/abdoulie-db-recovery or another separate task branch. Own docs/database-recovery.md and docs/evidence/database-recovery/; propose an isolated helper if useful. Coordinate edits to db/, API contracts, shared dependencies and cloud configuration. GCP billing stays disabled, and live-cluster checks await a coordinated reactivation.
