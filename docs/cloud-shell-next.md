# Deploy from a fresh Cloud Shell

The school project has billing disabled. Use the personal account's Cloud Shell and the existing project shown on its welcome screen. In GitHub, download the deployment branch ZIP or clone the private repository using your own GitHub login. Open a terminal at the root of the extracted checkout.

## Verify the destination

```sh
export TRAFFIC_PROJECT=project-779f06c2-8c83-42c2-adf
gcloud auth list --filter=status:ACTIVE --format='value(account)'
gcloud config set project "$TRAFFIC_PROJECT"
gcloud billing projects describe "$TRAFFIC_PROJECT" --format='value(billingEnabled)'
bash scripts/provision-demo.sh --plan
```

Check that the active account is your personal address, billing returns True, and the plan names the personal project. Export the same variable again in each new terminal. The plan prints the resources without creating them. Review the credit balance and expiry in Billing and set a project budget alert. This alert does not cap resource usage.

## Deploy and preview

```sh
bash scripts/provision-demo.sh --apply &&
bash scripts/deploy-base.sh &&
kubectl -n traffic port-forward svc/traffic-api 8000:80
```

Provisioning enables the APIs and creates a zonal cluster, two GKE worker VMs, a tooling VM and an Artifact Registry repository. Cloud Build builds both images in the selected project. Kubernetes deploys the images by digest, initializes PostgreSQL, and seeds the labelled synthetic incidents. Open Cloud Shell Web Preview on port **8000**. Press Ctrl+C to end the preview. The workloads keep running. If a command fails, inspect the error before proceeding. A quota or permissions error may require a change specific to this account.

## Verify live data and publish

1. Coordinate a single 511 collector across the team. Run `bash scripts/check-live-collector.sh` and enter the existing 511 token at the hidden prompt. Verify the collection and the API's live source and fetch timestamp. The periodic collector stays suspended until enabled explicitly.
2. Run `bash scripts/publish-https.sh` to create the public load balancer and obtain a trusted certificate. Enter a certificate contact email. Save the public dashboard and API URLs printed after the HTTPS checks pass.
3. Use the cached synthetic dataset for performance testing. Record autoscaling evidence separately from live-data validation. For monitoring and teardown, use [the runbook](runbook.md) with the personal project selected.

If HTTPS setup pauses after Traefik installs, inspect `kubectl -n ingress-system describe service traefik`. The publisher waits up to five minutes for a public IP and prints the Service events on timeout. Once an IP is assigned, rerun the publisher in the same project.
