# Runbook — local integration and GCP deployment

For a fresh GCP deployment, start with [the Cloud Shell instructions](cloud-shell-next.md). The school project has billing disabled. The personal deployment and public HTTPS endpoint require verification in Cloud Shell.

## Local demo and database integration

From the repository branch `feat/cloud-native-foundation`:

```sh
python -m venv .venv
# PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --reload
```

Without configuration the app serves labelled synthetic fixtures. For PostgreSQL integration, copy `.env.example` to `.env`, set a local `POSTGRES_PASSWORD` consisting of letters/numbers (or URL-encode reserved characters in DSNs), then:

```sh
docker compose up --build -d api
docker compose --profile tools run --rm seed-demo
```

The API at http://127.0.0.1:8000 now reads the shared database but still labels the seeded data **demo**. `DATA_MODE=live` selects the database repository; it does not override the stored dataset's provenance. The local Compose example uses one owner role for convenience. The GKE templates use separate owner, API reader and collector writer roles.

### First authenticated 511 collection

Put the received token in the ignored local `.env` as `SF511_API_TOKEN`. Do not paste it into an agent chat. Coordinate with all teammates so no other process is polling the same token. After reviewing the current 511 agreement and schema:

```sh
docker compose --profile tools run --rm collector
```

This is one controlled collection run; pagination or bounded retries may consume multiple requests. The collector uses HTTPS, suppresses credential-bearing HTTP logs and prints only fixed outcome codes, counts and snapshot IDs. Confirm `success` and check the dashboard's source/fetch time. If it fails, keep the outcome code for debugging; do not share the token, raw request URL or traceback. Previous valid data remains active. Start no automatic schedule until this check succeeds.

## GCP prerequisites and cost review

The project exists, but GKE, Compute Engine, disks, registry storage, load balancing, IPv4, logs and egress can incur charges. Before any creation commands, confirm billing/credit availability and agree a spending limit and teardown date with Alaa. A billing budget is an alert, not a hard spending cap. This runbook does not create resources automatically.

Proposed class-demo configuration: zonal GKE Standard cluster in us-central1-a, initially two e2-standard-2 workers, regular release channel, Dataplane V2 NetworkPolicy enforcement, Cloud Logging/Monitoring; one small GCE admin/build VM; one Traefik external load balancer; 5Gi PostgreSQL PVC. Check allocatable capacity after installing Prometheus/Grafana; do not use undersized e2-small nodes for this full stack. Final machine size and duration need a current price review before creation. Public non-secret settings are in deployment-config.env.example.

Enable the required APIs (Compute, GKE, Artifact Registry, Cloud Build, Logging, Monitoring) and create the resources only after the cost review. GKE workers provide the application VM layer; use the separate GCE VM to document Docker, gcloud and kubectl setup as required by the assignment. Use a dedicated node service account with registry read and logging/monitoring permissions. Avoid broad default Editor grants. Record the actual cluster version, topology, service account and costs in the final report.

## Build images and prepare Kubernetes configuration

On the GCE build/admin VM or Cloud Shell, with authorized access to this project:

```sh
gcloud config set project "${TRAFFIC_PROJECT:?Set TRAFFIC_PROJECT to the intended project ID first}"
gcloud auth configure-docker us-central1-docker.pkg.dev
# After an Artifact Registry Docker repository named traffic has been created:
gcloud builds submit --tag "us-central1-docker.pkg.dev/$TRAFFIC_PROJECT/traffic/api:REPLACE_COMMIT" .
# Collector image build can use Dockerfile.collector via Docker or a reviewed Cloud Build config.
```

Use immutable image digests in the final manifest. Configure kubectl for the actual cluster and verify `kubectl config current-context` before applying anything. Make a local copy of k8s/base and use `kubectl kustomize` / `kustomize edit set image` to replace `traffic-api:review` and `traffic-collector:review`. Do not apply the unrendered image placeholders.

### Secrets and schema

Create namespace `traffic`. Create a local ignored file holding these **Secret keys**; load it with `kubectl create secret generic traffic-secrets --namespace traffic --from-env-file=PATH`. Do not use literal secrets on command lines or save generated Secret YAML to git.

| Key | Meaning |
| --- | --- |
| postgresPassword | Initial PostgreSQL owner password |
| ownerDatabaseUrl | DSN for traffic_owner at traffic-db:5432/traffic |
| readerPassword | Password for traffic_api |
| writerPassword | Password for traffic_collector |
| apiDatabaseUrl | DSN for traffic_api, not the owner |
| collectorDatabaseUrl | DSN for traffic_collector, not the owner |
| apiToken | The received 511 token |

Use separate generated credentials and URL-encode DSN password characters. The `traffic-schema-v1` Job runs db.bootstrap to migrate and grant narrow table permissions. API service accounts do not mount Kubernetes tokens. Apply rendered base configuration, then check:

```sh
kubectl -n traffic get pods,jobs,deploy,svc,hpa
kubectl -n traffic wait --for=condition=complete job/traffic-schema-v1 --timeout=180s
kubectl -n traffic rollout status deployment/traffic-api
```

The CronJob starts **suspended**. Create one manual Job from it for the first controlled live check after schema readiness. Inspect only redacted outcome logs. Unsuspend the schedule only after success; concurrencyPolicy Forbid is supplemented by the database lock and persistent request budget. If the schema changes later, use a new migration Job name rather than overwriting immutable Job fields.

## Ingress, hostname and HTTPS

Install a reviewed, explicit Traefik Helm chart version in namespace `ingress-system` using k8s/ingress/traefik-values.yaml. Install a compatible cert-manager chart with CRDs. Record chart versions. Wait for the LoadBalancer external IP, then choose a hostname Alaa controls. A no-purchase demo hostname can be evaluated after the IP exists; DNS resolution and certificate issuance must be verified before committing to it.

Render k8s/ingress/ingress.template.yaml with the actual hostname and email. Test ACME staging issuance first. Staging certificates are intentionally untrusted; inspect readiness through kubectl instead of bypassing browser warnings. Change the Ingress issuer annotation to `letsencrypt-production` after staging succeeds and verify a trusted certificate. Only then enable Traefik HTTP-to-HTTPS redirection. Retain HTTP-01 reachability for renewal. Do not claim SSL complete from the YAML alone.

The Ingress routes exact `/`, prefix `/static`, and prefix `/api`. `/metrics`, `/docs` and health endpoints are not routed publicly. Confirm this with external requests; return a 404 or other denial for monitoring paths. Ingress controller access logs are disabled by default; application access logs never contain a provider token because browsers cannot call the provider through these endpoints.

## Monitoring and logging

Install an explicit kube-prometheus-stack chart version as release `monitoring` in namespace `monitoring` with monitoring/values.yaml. First create its `grafana-admin` Secret from a local ignored file with keys `admin-user` and `admin-password`. Grafana remains a ClusterIP service; use `kubectl port-forward` to view it. Metrics use ephemeral 24-hour storage for the class demo, so export evidence before teardown.

After the chart CRDs are ready, apply monitoring/service-monitor.yaml. Create a Grafana-sidecar ConfigMap from monitoring/dashboard.json in namespace monitoring and label it `grafana_dashboard=1`. The dashboard includes latency, request/error rate, CPU/memory, replicas, data age, latest collection success and request-budget use. Shared collector gauges appear on each API replica; use max/min as provided, never sum them across replicas.

Enable GKE workload logging and filter Cloud Logging by cluster, namespace traffic and container name. Capture collector outcome codes and API errors, excluding secrets. The collector uses fixed error messages; do not turn on httpx/httpcore debug logging. Verify NetworkPolicy DNS resolver behavior in the actual cluster; the base permits kube-system DNS and GKE's common NodeLocal DNS address, which must be checked against the deployed configuration.

## Benchmarks, recovery and demo evidence

Suspend real collection during load tests and explicitly seed a synthetic snapshot (label stays demo). Run Locust from a separate VM or laptop against the app's public API; use loadtests/locustfile.py and the measurement plan in loadtests/README.md. Do not benchmark 511 or map tiles. Targets are not results.

Demonstrate two API pods on separate nodes, controlled pod deletion and recovery, rolling update/rollback, HPA scale-out under load and scale-down stabilization. Avoid `kubectl scale` fighting an active HPA: use a reviewed overlay that omits the HPA for fixed one/two-replica baselines, then restore it for the autoscaling test. The database is a single point of failure: test backup/restore in an isolated temporary database and report that limitation.

## Teardown

After saving submission evidence, inventory and remove only this project's demo resources with Alaa: cluster, separate VM, load balancer/forwarding rules, unused static addresses, retained disks/PVCs, registry images and temporary benchmark resources. Deleting a cluster does not guarantee all disks or reserved IPs disappear. Review the billing dashboard afterward. Never delete unrelated lab resources or project data without explicit scope confirmation.

## Publish the map update and get shareable links

Use the feat/live-demo-map source on the existing bay-traffic-demo cluster. From the project root in Cloud Shell, run `bash scripts/publish-demo.sh`. Cloud Build builds only the API image. The script updates the running API by digest and waits for rollout, preserving the database, collector image, credentials and current collection schedule. The HTTPS step installs pinned Traefik and cert-manager releases and creates one external LoadBalancer for this demo. Enter your own certificate contact email when prompted. The GKE address determines the sslip.io hostname. The staging and production certificates have separate secrets. Only after trusted HTTPS requests succeed will the script print the dashboard, incidents and summary URLs. DNS/ACME retries can use `bash scripts/publish-https.sh` independently. The demo hostname follows the lifetime of the load balancer IP.

For live data, run `bash scripts/check-live-collector.sh` in your own authenticated shell and enter the token at the hidden prompt. Verify the job logged an actual success and that the API returns meta.mode=live. To continue refreshing every two minutes, run the CronJob enable command printed by that helper. Visible dashboard tabs check the cached API every two minutes. Applying filters also refreshes immediately. An unchanged snapshot preserves the map position and open incident. Leave collection paused for BJ’s synthetic test window. HTTPS availability and live provider data are independent checks.

## API rollout placement and shutdown follow-up

The initial rolling restart completed with 89 successful sampled HTTP requests and one five-second timeout. Both replacements landed on one worker. Keep [the original evidence](evidence/recovery/rolling-restart.md). The timeout's root cause is unconfirmed.

The revised API manifest requires per-revision hostname spread using DoNotSchedule, maxSkew 1, minDomains 2 and matchLabelKeys pod-template-hash. Two replicas of a revision therefore require two eligible workers. Counting each revision separately avoids relying on the predecessor's pod distribution during a rolling update. The existing maxSurge 1 / maxUnavailable 0 strategy remains. Hard one-pod-per-node anti-affinity would prevent a third surge pod on this two-worker cluster.

A 15-second Python preStop delay allows time for endpoint withdrawal before Uvicorn receives SIGTERM. The 45-second termination grace budget includes that hook, leaving approximately 30 seconds for application shutdown. Five seconds of continuous readiness are required before a replacement counts as available. These are rollout mitigations, not proof of the timeout's cause or of uninterrupted availability. The Python command is present in the API image.

Before applying, inspect the live Deployment's strategy, minReadySeconds, topologySpreadConstraints, termination grace, container name/image and lifecycle without printing its environment or Secrets. Confirm the personal-project kube context and two Ready, schedulable workers, then check capacity and recent scheduling events. Coordinate a quiet window with BJ so the rollout is separate from performance/HPA experiments.

Validate any patch with a server-side dry run first. Preserve the running image digest, credentials, collector, database and HPA. Never apply k8s/base/api.yaml directly to the running demo because its image is the review placeholder. Render with the verified current digest or apply a narrowly targeted patch after inspecting the live object. Keep the pre-change revision for recovery.

The first application of this change replaces pods that lack the new preStop hook. Wait for that rollout, confirm the new settings are present on the replacements and verify their node placement. Then start timestamped HTTP sampling in one terminal and a fresh rolling restart in another. Record request start time, response code, curl exit code and duration. HTTP 000 is no HTTP response. Preserve all failed samples. Check final Ready pods, ReplicaSets, revision history and HTTPS afterward. A timed-out rollout needs diagnosis, not repeated restarts.

If both workers are not eligible or the other lacks capacity, the stricter spread can leave replacements Pending. Check pod events and worker health. This intentionally exposes the two-worker dependency rather than silently co-locating both replicas. A completed restart still does not demonstrate a new-image update, rollback, database recovery or HPA scale-out.

References: [Kubernetes topology spread](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/) and [pod termination](https://kubernetes.io/docs/concepts/workloads/pods/pod-termination/).

### Operator retest completed

The live inspection, server-side patch dry run and configuration rollout completed. A subsequent monitored restart reported success with two Ready replacements on separate workers and 120 successful sampled requests / zero failures. See [the operator retest report](evidence/recovery/rolling-restart-retest.md) for timestamps, pod identities, CSV location and limitations. The initial timeout remains unexplained. Keep these configuration changes when updating the API image; reapplying manifests from the old Cloud Shell source checkout can revert them. The full CSV still needs export from Cloud Shell for the final evidence package.

## Requested billing stop and later resumption

Use [the pause/resume handoff](pause-resume.md) and scripts/export-resume-backup.sh before unlinking the personal project from billing. Stop status is unconfirmed until the operator supplies billingEnabled false. Export/download first; some resources can be removed while billing is disabled. Re-enabling can require a rebuild and a changed hostname. Do not delete the project or close the account. Keep source review branches, screenshots, retest CSVs and the private off-cloud database backup. Export is not proof of a tested restore. The prepared group message is in [group-update.md](group-update.md).

### Billing stop confirmed

Alaa supplied billingEnabled false for the personal project and uploaded the off-cloud backup. The expected archive files/header were inspected, and the full retest CSV verifies 120/120 successful requests. The backup/billing-stop milestone is complete. Use [the stop evidence](evidence/billing-stop.md) and [the resume checklist](pause-resume.md) when work resumes. No live restore or reactivation has been performed.
