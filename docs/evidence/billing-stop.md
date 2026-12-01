# Backup and project billing stop verified

## Operator confirmation

Alaa supplied successful output from:

```text
gcloud billing projects unlink project-779f06c2-8c83-42c2-adf
gcloud billing projects describe project-779f06c2-8c83-42c2-adf
billingAccountName: ''
billingEnabled: false
projectId: project-779f06c2-8c83-42c2-adf
```

This confirms that project billing was disabled. The assistant did not execute or independently query the GCP operation. No project deletion, billing-account closure or reactivation is reported.

## Downloaded backup inspected

The operator uploaded bay-traffic-resume-20261123T070316Z.tgz to the project conversation. It is therefore available outside the GCP project. The archive contains:

- traffic.dump, 20,899 bytes, with the PostgreSQL custom-archive PGDMP signature.
- database-contents.txt, 1,870 bytes.
- deployment-reference.yaml, 28,847 bytes.
- grafana-dashboard.yaml, 14,455 bytes.
- helm-releases.json, 575 bytes.
- billing-before.json, 207 bytes.
- traffic-restart-retest-20261123T064128Z.csv, 8,715 bytes.

Archive SHA-256: 9feb09939b311fec60ca4a7f13fbb3939835feb05f607abef7975bd3d57f167f

Only the expected inventory, archive header and request CSV were inspected. Database contents and billing account details were not printed or committed. The private bundle is retained by the operator and in the project conversation; it is not in git.

The full CSV was parsed. It contains 120 request rows, all with curl exit 0 and HTTP 200, from 2026-11-23T06:41:28Z to 06:43:51Z. Its non-secret request evidence is copied to [the retest CSV](recovery/rolling-restart-retest-http.csv). This verifies the previously supplied aggregate counts.

## State and remaining work

The backup/download and billing-stop milestone is complete. A successful database restore and service reactivation have not been demonstrated. Some cloud resources may be removed while billing is disabled, so resumption requires inspection and possible rebuild/restore. Keep the 511 token privately for re-entry. Old incurred usage can appear after the stop. See [pause/resume](../pause-resume.md) before the next live test window.

The operator can close GCP browser/Cloud Shell tabs. Source reviews, local development, benchmark preparation and report/slides work can continue. Adding teammates later uses project IAM with roles appropriate to their tasks; no access changes were requested for a named account in this turn.
