# Continue in your own Cloud Shell

The assistant's browser could not access console.cloud.google.com (Site Unavailable, including one reload). GitHub access works. No GCP resources have been created by the assistant. Alaa reports approximately $250 of free credits and authorizes using them for this class project; that is not a hard billing cap.

## Open the code

Open the foundation branch in GitHub: https://github.com/4pi314/bay-area-traffic-dashboard/tree/feat/cloud-native-foundation. Use Code → Download ZIP while signed in. In your own Google Cloud Console, select project bay-area-traffic-dashboard and open Cloud Shell. Upload that ZIP through Cloud Shell's upload menu, unzip it, and cd into the extracted repository folder. Alternatively, clone the private branch using your own existing GitHub authentication; do not paste a GitHub token into chat or put it into a clone URL.

## Review and run infrastructure setup

```sh
bash scripts/provision-demo.sh --plan
```

The proposed setup uses two fixed e2-standard-2 workers in a single zone, a small separate GCE tooling VM that schedules its stop after 15 minutes, and Artifact Registry. It creates a keyless node account with node-operation and repository-image-read permissions, not a service-account JSON key. It does not buy a domain or set up an application load balancer yet.

For planning: the current official us-central1 on-demand worker price is $0.06701142/node-hour. Two workers over eight days are about $25.73 for worker compute alone. Cluster management is separately $0.10/hour before applicable credits; budget another $19.20 over eight days conservatively because this account may already use its monthly GKE allowance. Disks, IPv4, tooling VM, later load balancing, logs/egress and image storage add cost. Review the current console estimate and other existing projects' consumption. Aim to keep this demo's total below $75 of the available credits, then remove resources promptly after evidence/submission. This is a planning allowance, not a guaranteed bill or automatic limit.

Sources: https://cloud.google.com/products/compute/pricing/general-purpose and https://cloud.google.com/kubernetes-engine/pricing. Price review: November 22, 2026. Create a project-scoped billing alert if available, remembering that alerts do not stop spending.

When you have reviewed the plan and billing/credit status:

```sh
bash scripts/provision-demo.sh --apply
```

This can take several minutes. The script is syntax-checked but has not been run against GCP. If it fails, share the error text after checking it contains no credentials; do not rerun blindly or enable unrelated services.

## Deploy a clearly labelled database-backed demo

After infrastructure succeeds, review scripts/deploy-base.sh, then:

```sh
bash scripts/deploy-base.sh
```

It builds/pushes both images, resolves their digests, creates credentials directly in the project without printing them, applies the base configuration and seeds synthetic data. Existing Secrets are retained on rerun. This script recreates only the named idempotent schema setup Job; it does not delete the database volume. It leaves real collection suspended and sends no 511 request.

Preview with the port-forward command printed at the end. After that, follow docs/runbook.md for Traefik, a hostname, Let's Encrypt staging then production, monitoring, benchmarks and recovery evidence. For one controlled live collection, review and run bash scripts/check-live-collector.sh. It prompts for the existing 511 token with hidden terminal input, patches only that Secret key without printing it, then runs one collection Job. It does not automatically unsuspend recurring collection. A free IP-based hostname from nip.io/sslip.io may be suitable for the class demo once its DNS and certificate issuance are verified; it is not yet assigned.

Keep the source token out of screenshots and logs. The next session can work from your actual terminal output and deployment status. GCP creation, TLS, monitoring and benchmarks remain unverified until those steps have actually run.
