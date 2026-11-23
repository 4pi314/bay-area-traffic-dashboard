# Pause, billing stop and resumption handoff

## Current state

Alaa supplied successful project billing-unlink output with billingEnabled false and an empty billing account association. The downloaded backup was uploaded and its expected contents inspected. The full retest CSV confirms 120/120 successful requests. The backup/download and billing-stop milestone is complete. See [the stop evidence](evidence/billing-stop.md). Reactivation and a real database restore remain untested.

Personal project: project-779f06c2-8c83-42c2-adf. Cluster: bay-traffic-demo in us-central1-a. The school project had billing disabled earlier and is outside this operation. Keep the project itself and the Cloud Billing account. No deletion, closure or merge is part of this handoff.

## Decision

A compute-only pause is not a guarantee of zero new charges. Disks, registry/object storage, networking resources and any applicable cluster fees can remain. The chosen full billing-stop path is backup/download first, then unlink only the personal project from billing.

Google documents that unlinking stops billable project services, but some resources may be removed and non-recoverable. This is not guaranteed suspend/resume. Old usage can appear later, up to two days after disablement. Re-enabling may require recreating infrastructure, restoring data and issuing certificates for a new IP/hostname. The trial's calendar does not become a new trial.

Sources checked November 22, 2026:
- https://docs.cloud.google.com/billing/docs/how-to/modify-project
- https://docs.cloud.google.com/billing/docs/how-to/restart-services
- https://docs.cloud.google.com/sdk/gcloud/reference/billing/projects/unlink
- https://docs.cloud.google.com/shell/docs/using-cloudshell-command
- https://www.postgresql.org/docs/17/app-pgdump.html

## Export before disabling billing

Run scripts/export-resume-backup.sh in the authenticated personal-account Cloud Shell. It verifies the exact context, saves the billing association, suspends the collector, exports a custom-format PostgreSQL archive, checks that pg_restore can list its contents, saves non-Secret deployment reference inventory, the Grafana dashboard, Helm release versions and retest CSV files, then packages/downloads a private archive.

No Kubernetes Secrets or TLS private keys are exported. Keep the 511 token privately for re-entry; database/Grafana passwords can be regenerated during a rebuild. Do not upload the private operational backup to git, Trello or chat. The export/listing checks do not prove a restore succeeded. The script has no billing mutation or resource deletion.

Download the archive onto the operator's computer and open it to confirm traffic.dump and supporting files are present. GitHub already holds code/evidence documentation; original screenshots remain with the project conversation. Monitoring history is ephemeral and is not included in this backup. Save any additional screenshots before the stop.

## Stop new project usage charges

Only after the off-cloud backup is verified, run:

```bash
gcloud billing projects unlink project-779f06c2-8c83-42c2-adf
gcloud billing projects describe project-779f06c2-8c83-42c2-adf \
  --format='yaml(projectId,billingAccountName,billingEnabled)'
```

The required result is billingEnabled: false. The operator supplied the required false result; see the stop evidence. Exact unlink timestamp was not included. Scope is this project, not every project on the billing account. Previously accrued charges remain payable/credit-consuming. Do not mark the pause task complete before verification.

## Resume checklist

1. Locate the downloaded backup, privately held 511 token, current GitHub review branch and saved billing-before.json.
2. Relink the same project to the intended active billing account using the ID saved before shutdown. Do not create another trial. Verify billingEnabled true. Services can take time to recover.
3. Inspect clusters, node pools, VMs, disks, addresses, registry images, buckets and IAM before provisioning. Do not blindly run create scripts against surviving resources.
4. Review and use current cumulative source. Rebuild missing infrastructure/images, preserving the improved rollout settings. The old /tmp Cloud Shell checkout is not a durable source.
5. Reuse healthy surviving data only after inspection, or restore traffic.dump into a fresh PostgreSQL database and run bootstrap grants with regenerated credentials. Test restore in isolation; never overwrite a surviving database blindly.
6. Recreate app/Grafana Secrets privately and enter the 511 token through the hidden helper if needed. Keep collection suspended during restoration and BJ's synthetic benchmarks.
7. Check database/schema readiness, API replicas on separate workers, registry access and the current context. Restore monitoring and exact current Cloud Shell origin settings.
8. Reconfigure DNS/TLS if the external address changed. The old sslip.io URL is not guaranteed to return.
9. Make one controlled collection and verify live provenance/freshness before enabling the two-minute schedule. Confirm quota accounting and coordinate anyone sharing the token.
10. Resume a scheduled group testing window, capture evidence and update the pause/resume Trello card.

## Group handoff

The core technical build is approximately 80% complete as a subjective planning estimate. There is no verified 80% score or weighted final-deliverable completion calculation. See docs/requirements.md for evidence and remaining work, and docs/group-update.md for the copyable message. BJ retains performance/HPA ownership; the Omar/Abdoulie split in that message is a proposal awaiting their confirmation.
