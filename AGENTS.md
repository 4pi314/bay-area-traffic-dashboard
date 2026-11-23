# Instructions for contributors and their AI agents

## Project agreement

Implement the accepted Bay Area Traffic Dashboard design in `docs/architecture.md`. Read README.md, docs/api-contract.md and the selected Trello card before changes. This is a four-person course project; human contributors own, review and explain all AI-assisted work.

## Collaboration

1. Confirm the task and folder owner in Trello. If nobody owns it, ask the coordinating human rather than assuming ownership of another contributor's work.
2. Inspect `git status` and the current branch. Preserve existing edits. Use a task branch such as `feat/collector-snapshots` or a separate worktree. Never force-push, reset another person's work, or write directly to main.
3. Keep changes in the task scope. Frontend: app/static/. Backend: app/main.py, app/models.py, app/repository.py, db/. Collector: collector/. Infrastructure: k8s/, monitoring/, loadtests/. Tests belong to each workstream. Shared dependencies, workflow files and API contracts require coordination before concurrent edits.
4. Implement in small commits. Open a PR with the Trello link, behavior, validation commands/results and remaining limitations. Require one teammate review before merge; the human resolves overlap and shared-file changes.
5. Update docs/status.md and relevant runbook sections. Record a handoff with changed files, public interfaces, test results, blockers and next task. Do not claim a test passed unless you ran it.

## Architecture and quality

- FastAPI and same-origin HTML/JavaScript/Leaflet; PostgreSQL is the planned shared store. Stateless API replicas read an active, atomically published snapshot. Do not poll 511 from each API replica or each browser.
- Keep the agreed response shape stable. Discuss migrations or endpoint changes with the other workstreams before implementing them. Use parameter validation, parameterized SQL, explicit transactions and meaningful failure tests.
- Synthetic fixtures must remain labelled demo. A failed live collection must retain the prior valid snapshot and expose freshness; it must never relabel demo data as live. Do not invent incident severity, travel times or source timestamps.
- Provider budget: one collector, two-minute planned schedule, 45 total outbound attempts per rolling hour including pagination/retries, protected by shared database accounting and a lock. Recheck current official terms before integration. ConcurrencyPolicy Forbid alone is not a global quota guard.
- API liveness checks the process; final live readiness checks database/schema, not availability of 511. An empty but initialized store can be ready. Document the starter's current fail-closed live mode.
- All benchmarks use cached or recorded data; do not load-test 511 or map tiles. Report targets separately from measurements.

## Credentials and external changes

- Never read out, print, commit or send tokens, private keys, environment contents or credential-bearing URLs. Use ignored environment files locally and restricted Secrets in the cluster. Redact request query strings and HTTP client exception text.
- Do not ask humans to paste tokens into chat or commit them. Stop if a credential is already exposed and notify the coordinating human for rotation.
- No billable resource creation, domain purchase, GCP deployment, public publishing or production data deletion without the coordinating human's authorization. Prepare and validate reviewable configuration first.
- No autonomous teammate invitations, messages or merge approvals. The human controls access and final submission.

## Verification

Run `python -m unittest discover -s tests -v` for application changes and appropriate integration tests for your task. Verify frontend changes in a browser. Verify Docker builds on a Docker-capable machine and Kubernetes changes against a real test cluster. Distinguish not run, failed and passed. Never mark all course requirements complete based on unit tests alone.
