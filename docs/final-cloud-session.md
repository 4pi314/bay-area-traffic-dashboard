# Final GCP session for Alaa

Prepared and implemented by Alaa Alahmad. This is the remaining operator sequence, not a record of commands already run. Billing was disabled after the previous demo. We must inspect survivors before rebuilding; the old public IP and hostname are not guaranteed to return.

## 1. Open the current source

The default main branch held only the initial README before final review. Use the full branch now, which also explains the teammate's apparent missing-code issue:

```sh
git clone --branch feat/alaa-final-readiness https://github.com/4pi314/bay-area-traffic-dashboard.git
cd bay-area-traffic-dashboard
export TRAFFIC_PROJECT=project-779f06c2-8c83-42c2-adf
gcloud config set project "$TRAFFIC_PROJECT"
gcloud billing projects describe "$TRAFFIC_PROJECT" --format='yaml(projectId,billingAccountName,billingEnabled)'
```

Use your own GitHub sign-in. If cloning is inconvenient in Cloud Shell, download the ZIP of that branch from GitHub and extract it into your persistent home directory, not /tmp. Keep the off-cloud resume archive available separately. It contains private DB/billing details and must not be added to git.

## 2. Reconnect billing and inspect resources

Alaa reconnects the intended billing account through Billing in Google Cloud Console when ready for charges to resume. Do not create a different project. Confirm the resulting billingEnabled true, then inspect:

```sh
gcloud container clusters list --project="$TRAFFIC_PROJECT"
gcloud compute instances list --project="$TRAFFIC_PROJECT"
gcloud compute disks list --project="$TRAFFIC_PROJECT"
gcloud artifacts repositories list --location=us-central1 --project="$TRAFFIC_PROJECT"
```

If the cluster survives, get credentials and check workloads. If resources disappeared, run the existing provision helper only after reviewing its plan/cost. The plan uses two e2-standard-2 GKE workers and a small tooling VM. Do not increase disks just because of the generic under-200GB warning.

```sh
bash scripts/provision-demo.sh --plan
# Only if missing resources need rebuilding:
# bash scripts/provision-demo.sh --apply
gcloud container clusters get-credentials bay-traffic-demo --zone=us-central1-a --project="$TRAFFIC_PROJECT"
kubectl config current-context
kubectl get nodes
kubectl -n traffic get pods,svc,pvc,cronjob
```

Expected context: gke_project-779f06c2-8c83-42c2-adf_us-central1-a_bay-traffic-demo.

## 3. Preserve or restore the database, then deploy the new image

If the existing DB is healthy, preserve it. If missing, follow docs/pause-resume.md: restore the private archive into an isolated fresh PostgreSQL target first, bootstrap reader/writer grants, compare counts and verify API readiness before making it the shared store. The synthetic local restore test is already complete; it does not verify this private archive in GKE.

The existing deploy helper builds both images by digest and preserves an active live snapshot instead of overwriting it. It suspends the collector for safe changes:

```sh
bash scripts/deploy-base.sh
kubectl -n traffic get deployment traffic-api -o jsonpath='{.spec.template.spec.containers[0].image}'
```

Record the previous digest before updating if available, so we can demonstrate a real version rollback. Recreated credentials/token must be entered privately through the existing helper. If Cloud Build IAM errors recur, identify its actual build service account before granting repository writer, source-object reader and logging writer permissions; do not grant broad Editor.

## 4. Publish trusted HTTPS and restore monitoring

```sh
bash scripts/publish-https.sh
```

Use the hostname printed by the successful script. Set TRAFFIC_URL to that current origin, without a path/query. Verify the dashboard and both JSON endpoints with normal certificate validation. Do not bypass a TLS warning. Check that /metrics, /docs and /readyz are not publicly routed. Reinstall monitoring using monitoring/values.yaml and the pinned chart version from the saved Helm inventory if missing, otherwise preserve it. Update the Grafana ConfigMap from monitoring/dashboard.json to include the zero-error fallback.

```sh
kubectl apply -f monitoring/service-monitor.yaml
kubectl -n monitoring create configmap traffic-dashboard --from-file=traffic-dashboard.json=monitoring/dashboard.json --dry-run=client -o yaml | kubectl apply -f -
kubectl -n monitoring label configmap traffic-dashboard grafana_dashboard=1 --overwrite
bash scripts/cloud-evidence.sh --check
```

Grafana stays private behind port-forward. Its trusted origin must match the exact Cloud Shell preview hostname, including spelling, with the scheme where required by the running Grafana configuration. Do not disable CSRF protection.

## 5. Capture the missing cloud evidence

1. View the new UI on desktop/mobile. Play and skip the globe introduction, switch Streets/Aerial, filter a corridor and search the map area. Confirm real map tiles and source/freshness. Automated browser tests substitute tiles, so actual provider availability still needs this visual check.
2. Capture node/VM tooling versions, deployment/Services, DaemonSets (node exporter), Jobs/CronJob and scheduler/node placement. The group project does not require five different apps; the separate HW5 does.
3. Run a trusted distribution check after at least two API pods are Ready:

```sh
python3 -m scripts.verify_distribution --host "$TRAFFIC_URL" --output test-artifacts/distribution.json
```

4. Record a concurrent HTTP monitor in terminal 2 while the version update/rollback runs in terminal 1. Set TRAFFIC_NEW_IMAGE to the different immutable API digest already built; the helper returns to the previous digest. If the current image is already the new image, we will select the known previous/new pair together.

```sh
# Terminal 2, before rollout:
python3 -m scripts.monitor_http --host "$TRAFFIC_URL" --samples 180 --output test-artifacts/version-rollout-http.csv
# Terminal 1:
bash scripts/cloud-evidence.sh --rollout
```

5. Verify runtime RBAC, default-deny NetworkPolicy and allowed API-to-DB/monitoring paths. The read-only check helper records RBAC output. Use a temporary approved test pod for positive/negative network probes, retaining exit codes; no cluster secrets should be printed. Capture the collector's fixed JSON outcome in Cloud Logging after one controlled collection. Store screenshots and sanitized outputs.
6. Verify database persistence across a controlled DB pod restart after a backup, recording counts and downtime. This can briefly interrupt the app because the DB is a single instance. Do it outside the availability/load benchmark.

## 6. Controlled benchmarks

Install the pinned load-test requirements. Prefer the existing GCE admin VM as generator, matching the proposal, after verifying its tools and stop schedule. It currently schedules shutdown after 15 minutes, so an approved benchmark window needs that schedule reviewed; nine measured runs plus warmups exceed it. Cloud Shell is an alternative with a clearly stated generator limitation.

Preserve the live snapshot/backup, suspend collection and seed an explicit synthetic PostgreSQL snapshot using the existing deployment/runbook procedure. Never seed over the only copy of required data. Confirm the UI/API says demo, and leave the same snapshot unchanged throughout the comparison.

```sh
python3 -m pip install -r loadtests/requirements.txt
bash scripts/cloud-evidence.sh --benchmarks
```

This sequences fixed 1/fixed 2/HPA at 50/100/200 users with ten-minute measured runs plus separate warmups. Allow at least 100 minutes plus configuration transitions. Keep raw CSVs and resource samples even if a target fails. Observe actual scale-out/down; an HPA object alone is not proof of scaling. To use a separate generator, run the Python runner per configuration while the operator changes replicas/HPA and records resource samples.

After testing, restore the intended data/collector state. Run one controlled live collection first, verify success and remaining quota, then unsuspend the two-minute collector schedule. Do not permit parallel collectors using the shared token.

## 7. Finish the submission

Copy sanitized GKE result summaries, raw measured CSVs and screenshots into docs/evidence/. Update docs/performance.md and the final report with the actual target outcomes and tuning comparison. Replace the presentation's pending cloud-results slide with those measured results. Rehearse the in-class demo and submit through Canvas. Cloud checks, rehearsal and submission must not be marked complete from this prepared guide alone.

Keep cloud charges limited to the agreed demo window. Export current evidence/backup before the chosen pause/teardown. A compute pause can retain disks and networking costs; billing unlink is a cold stop with possible rebuild, not a guaranteed one-click pause.
