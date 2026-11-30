> November 30 update: Alaa has taken over remaining implementation. Original assignments below are historical. Use feat/alaa-final-readiness / PR #11; local recovery/security work and benchmark tooling are now completed by Alaa. Cloud measurements remain pending. Teammates should refrain from edits as requested; view-only permissions are not technically enforced. See access-status.md and final-cloud-session.md.

# Start work while GCP is off

Access verified November 23, 2026 (Pacific): GitHub users Studentaiuwa-hue and mbj1994 both have write access. Trello board members are @abdoulieebah1 and @mamadoubjallow. Current task ownership and GitHub issue assignments are confirmed. Both Trello task cards have verified member-badge assignments to their respective current accounts.

## Your task

| Contributor | GitHub task | Branch | File scope |
| --- | --- | --- | --- |
| Abdoulie E Bah | [#10: database restore and security checks](https://github.com/4pi314/bay-area-traffic-dashboard/issues/10) | test/abdoulie-db-recovery | docs/database-recovery.md, docs/evidence/database-recovery/; coordinate any isolated scripts/ helper |
| BJ (Mamadou B Jallow) | [#2: performance and autoscaling evidence](https://github.com/4pi314/bay-area-traffic-dashboard/issues/2) | feat/bj-performance-evidence | loadtests/, docs/performance.md, docs/evidence/performance/ |

Alaa coordinates integration and cloud operation. Omar's account and report/slides ownership still need confirmation. Everyone reviews code and explains their own contribution.

## Clone the current code

Install Git, Docker with Compose v2, and authenticate GitHub with your own account. Python 3.12 or 3.13 is needed if running Python outside Docker. Docker must be running.

The cumulative code is on PR #9, not the default main branch. Until Alaa coordinates the stacked review/merge:

```sh
git clone --branch ops/pause-resume-handoff https://github.com/4pi314/bay-area-traffic-dashboard.git
cd bay-area-traffic-dashboard
git status
# Abdoulie:
git switch -c test/abdoulie-db-recovery
# BJ instead uses: git switch -c feat/bj-performance-evidence
```

Use only your own task branch/checkout. Read AGENTS.md, README.md, docs/team-workflow.md, docs/architecture.md, docs/api-contract.md, your issue and the relevant runbook before editing.

## Run the database-backed local demo

Copy .env.example to the ignored .env file. Set your own non-empty POSTGRES_PASSWORD locally, using letters/numbers for the simple DSN example. Leave SF511_API_TOKEN empty. Do not paste .env contents or credentials into chats, issues or PRs.

```sh
docker compose version
docker compose up --build -d api
docker compose --profile tools run --rm seed-demo
docker compose ps
curl --fail http://127.0.0.1:8000/readyz
curl --fail http://127.0.0.1:8000/api/summary
```

Open http://127.0.0.1:8000/ and check the map/list and filters. The seeded data must remain labelled demo. Compose's DATA_MODE=live selects the PostgreSQL repository; it does not make synthetic data live. The collector is opt-in and must not be run for these tasks. Port 8000 and PostgreSQL port 5432 must be free.

The Compose example uses one database owner for convenience. It does not prove reader/writer isolation. Abdoulie's task must explicitly bootstrap/test separate roles and restore into a fresh isolated database. Follow docs/runbook.md and issue #10.

Stop the local containers when done with `docker compose stop`. It retains local data. Do not remove the local volume while keeping restore evidence.

## First checkpoint and PR

Each teammate should record in their issue:
- Successful clone and the commit used.
- Local containers ready, API returning demo data, and the task branch name.
- Their plan, any setup blocker and the next deliverable.

These workstation checks have not been verified on either teammate's machine. Access and instructions are ready; individual setup is still their first task.

Abdoulie: actually run a fresh restore, compare counts/active snapshot, verify API reads and reader/writer grants, then record timings, versions and limitations. Keep the private cloud backup out of git; synthetic local recovery can begin without it.

BJ: validate the existing Locust workload against this local database-backed app and prepare a reproducible runner/results template. Record the exact Locust version. Label local checks as local; final GKE benchmarks and HPA measurements wait for the shared cloud test window.

Push only explicit task files, then open a PR with base ops/pause-resume-handoff for now. Link the issue/card, include commands actually run and their outcomes, and request a teammate review. Do not self-merge or push into the shared branch. Coordinate rebasing/base changes after Alaa merges the stack. Move the Trello task to In progress when starting, then Review when evidence is ready.

## Cloud access later

GCP project billing is disabled. The former public URL is not an active test target. Do not re-enable billing or create replacement paid infrastructure.

Neither task needs GCP access now. Prefer one shared deployment for final evidence. Alaa can operate cluster changes while BJ runs the load generator from a laptop; Abdoulie can prepare local recovery/security checks first. If direct cluster access becomes necessary, provide the Google-account email to Alaa and agree task-specific project IAM and Kubernetes RBAC. Trello/GitHub access does not grant GCP access. Do not share Alaa's login or service-account keys.

A teammate may use their own GCP sandbox by agreement, but it is optional, billed separately and must have clearly labelled environment-specific results. A duplicate full deployment is not required. It does not replace measurements or recovery validation against the shared final deployment.
