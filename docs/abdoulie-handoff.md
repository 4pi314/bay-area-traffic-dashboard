> November 30 update: Alaa has taken over remaining implementation. Original assignments below are historical. Use feat/alaa-final-readiness / PR #11; local recovery/security work and benchmark tooling are now completed by Alaa. Cloud measurements remain pending. Teammates should refrain from edits as requested; view-only permissions are not technically enforced. See access-status.md and final-cloud-session.md.

# Abdoulie task handoff

Owner: Abdoulie E Bah. GitHub: Studentaiuwa-hue (write access verified). Current Trello: @abdoulieebah1 (board membership verified); replaces the former Trello identity.

## Goal
Prove that the dashboard database can be restored into an isolated environment and document the database/security checks needed before the final demo. The application, collector and schema are already implemented; this task verifies recovery rather than rebuilding them.

## Start now while GCP is off
- Read docs/team-start.md, AGENTS.md, README.md, docs/architecture.md, docs/api-contract.md, docs/status.md, docs/requirements.md and docs/pause-resume.md.
- Start from the cumulative ops/pause-resume-handoff branch (PR #9), not main, until Alaa coordinates the review/merge. Use your own branch, such as test/abdoulie-db-recovery, and a separate local checkout/worktree. Set ops/pause-resume-handoff as your PR base for now.
- Use local Docker/PostgreSQL 17 and synthetic fixtures. No GCP billing, cloud access or 511 token is needed to prepare and run the local recovery exercise.
- Use only disposable databases/containers. Preserve the dataset's demo label and never call the live provider during tests.

## Deliverables
1. Write a repeatable backup/restore procedure. Export a custom-format pg_dump, restore it into a fresh isolated database, recreate/bootstrap the reader/writer roles and grants, and start the API against the restored database.
2. Capture versions and the exact commands actually run. Compare snapshot/incident counts and the active snapshot before/after, verify API summary/list and database readiness, and record restore duration and any failure.
3. Verify database permissions: API reader can read but cannot write; collector writer has only the intended grants. Review existing non-root, Secret-reference, RBAC and NetworkPolicy configuration and document which checks are static/local versus still requiring the live cluster.
4. Store a clear report at docs/database-recovery.md with sanitized evidence under docs/evidence/database-recovery/. A small isolated helper under scripts/ may be proposed if needed. Do not commit credentials, raw environment dumps, the private resume bundle, real tokens or billing details.
5. Link findings to final-report/presentation requirements, including the single PostgreSQL instance availability limitation. Record local recovery as local; leave actual GKE restore/public-path/RBAC checks pending until Alaa coordinates reactivation.

## Acceptance
- Another teammate can follow the documented local procedure.
- A fresh isolated restore is actually run, with before/after counts and a working API against the restored store.
- Role-permission checks and their outcomes are recorded honestly.
- Open a PR linking this issue and the Trello task. Include commands/results, blockers and remaining cloud checks; request teammate review and do not self-merge.
- Update Trello when starting and when ready for review.

Coordinate with Alaa before changing db/, shared dependencies, API contracts or deployment/monitoring files. BJ retains performance/HPA ownership. Omar's report/slides ownership remains to be confirmed. GCP billing is disabled; no reactivation, billable provisioning or changes to shared cloud data are part of this task.


Trello: https://trello.com/c/kGKB1MKB/23-abdoulie-database-restore-and-security-verification

Access and GitHub issue assignment are verified. The Trello description/checklist are prepared and the card's Members badge is assigned to @abdoulieebah1 and verified. Local-machine setup and task execution remain unverified. See [first-session guide](team-start.md).
