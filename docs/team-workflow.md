> November 30 update: Alaa has taken over remaining implementation. Original assignments below are historical. Use feat/alaa-final-readiness / PR #11; local recovery/security work and benchmark tooling are now completed by Alaa. Cloud measurements remain pending. Teammates should refrain from edits as requested; view-only permissions are not technically enforced. See access-status.md and final-cloud-session.md.

# Team workflow and ownership

Read [the first-session guide](team-start.md), AGENTS.md, [current status](status.md) and your assigned issue before changing code. The API, collector, database integration and deployment already exist; remaining tasks verify and improve this implementation.

## Confirmed accounts and tasks — November 23, 2026

| Person | GitHub | Trello | Task |
| --- | --- | --- | --- |
| Alaa | 4pi314 | @alaaalahmad1 | Integration, deployment and cloud pause/resumption |
| BJ | mbj1994 | @mamadoubjallow | [Issue #2](https://github.com/4pi314/bay-area-traffic-dashboard/issues/2): benchmarks and HPA evidence |
| Abdoulie E Bah | Studentaiuwa-hue | @abdoulieebah1 | [Issue #10](https://github.com/4pi314/bay-area-traffic-dashboard/issues/10): isolated database restore and security evidence |
| Omar | To confirm | To confirm | Report/slides and remaining work to agree with Alaa |

Both teammates' GitHub write access and their issue assignments are verified. Both current Trello identities are board members. Abdoulie's current identity replaces the former Trello account. Both task cards' Members badges are now assigned to their current accounts and verified. Individual clean-clone/local-run checks remain pending.

## Branches, scope and review

The current cumulative source is ops/pause-resume-handoff ([PR #9](https://github.com/4pi314/bay-area-traffic-dashboard/pull/9)), stacked on prior implementation PRs. Main still awaits teammate review/merge. Clone that branch and create a separate task branch. For now, set your PR base to ops/pause-resume-handoff; coordinate rebasing/base changes when Alaa merges the stack.

Abdoulie uses test/abdoulie-db-recovery and owns docs/database-recovery.md plus docs/evidence/database-recovery/. An isolated scripts/ helper can be proposed. BJ uses feat/bj-performance-evidence and owns loadtests/, docs/performance.md and docs/evidence/performance/. Coordinate before editing db/, application contracts, shared dependencies or deployment/monitoring settings. Do not independently rebuild the application.

Use Trello for Start here, Ready, In progress, Review and Done. GitHub holds code, issues, evidence and reviews. Mark a scoped milestone Done only with recorded acceptance evidence; keep missing checks on open follow-ups. A Done evidence milestone does not imply a merged PR.

Commit explicit task paths, include actual validation results and limitations, link the issue and Trello task, then request one teammate review. No direct main/shared-branch pushes, force-pushes or self-merges. Give each person/AI agent a separate branch and checkout/worktree; do not modify the same checkout concurrently.

## Prompt for your AI assistant

> Read AGENTS.md, README.md, docs/team-start.md, docs/status.md, docs/architecture.md and docs/api-contract.md. My task is [issue/card URL] and my agreed file scope is [paths]. Inspect git status and the current branch, preserve existing changes and work on my separate task branch. Coordinate shared-contract/dependency changes. Run relevant checks and distinguish passed, failed and not run. Include evidence, blockers and next steps in a PR for teammate review. Do not expose credentials, deploy paid resources or merge without the coordinating human's authorization.

## Work while the cloud is stopped

Use local Docker/PostgreSQL 17 and synthetic fixtures. No 511 token or GCP login is required. Each teammate first confirms a clean clone and a working database-backed local demo in their issue.

Billing remains disabled. Alaa coordinates reactivation and the shared test window. BJ can prepare the harness locally and later run it against the shared GCP endpoint while Alaa controls replica/HPA configurations. Abdoulie runs isolated local recovery/role checks and explicitly leaves live GKE checks pending.

GCP permissions are separate from GitHub/Trello. If direct access is needed later, Alaa needs the teammate's Google-account email and a defined task before granting appropriate project IAM/Kubernetes RBAC. An independent paid GCP project is not required.

## Final handoff

Everyone contributes evidence and report material for their own work, reviews PRs and rehearses their contribution. Keep local checks separate from live GKE evidence and targets separate from measurements. Confirm system-design submission independently. Final group project deadline: November 30, 2026, 9:00pm Pacific; plan rehearsal by November 29.
