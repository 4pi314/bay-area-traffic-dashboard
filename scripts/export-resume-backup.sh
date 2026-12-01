#!/usr/bin/env bash
# Export a resume bundle locally before a project billing stop. Never exports Secrets.
set -euo pipefail
umask 077

traffic_project=project-779f06c2-8c83-42c2-adf
expected_context="gke_${traffic_project}_us-central1-a_bay-traffic-demo"
if [[ "$(kubectl config current-context)" != "$expected_context" ]]; then
  echo "Unexpected Kubernetes context. No backup or billing change performed." >&2
  exit 1
fi

backup_dir=$(mktemp -d "$HOME/bay-traffic-resume.XXXXXX")
archive="$HOME/bay-traffic-resume-$(date -u +%Y%m%dT%H%M%SZ).tgz"

# Record billing association for later relinking, then pause new provider collections.
gcloud billing projects describe "$traffic_project" --format=json > "$backup_dir/billing-before.json"
kubectl -n traffic patch cronjob traffic-collector --type=merge -p '{"spec":{"suspend":true}}'

# No tty allocation when streaming a binary pg_dump archive.
kubectl -n traffic exec traffic-db-0 -c postgres -- \
  pg_dump -U traffic_owner -d traffic --format=custom --no-owner --no-acl \
  > "$backup_dir/traffic.dump"
test -s "$backup_dir/traffic.dump"
kubectl -n traffic exec -i traffic-db-0 -c postgres -- pg_restore --list \
  < "$backup_dir/traffic.dump" > "$backup_dir/database-contents.txt"

# Reference inventory. Re-render clean manifests before restoring, not this raw export.
kubectl -n traffic get deployment,statefulset,cronjob,service,hpa,pdb,networkpolicy,pvc,ingress \
  -o yaml > "$backup_dir/traffic-reference.yaml"
kubectl -n traffic get pods -o wide > "$backup_dir/pods.txt"
kubectl -n monitoring get configmap traffic-dashboard -o yaml > "$backup_dir/grafana-dashboard.yaml"
helm list -A -o json > "$backup_dir/helm-releases.json"
gcloud compute instances list --project="$traffic_project" \
  --format='table(name,zone,status,machineType)' > "$backup_dir/instances.txt"

for sample in "$HOME"/traffic-restart-retest-*.csv; do
  if [[ -f "$sample" ]]; then cp "$sample" "$backup_dir/"; fi
done

cat > "$backup_dir/RESUME-NOTES.txt" <<'NOTES'
Project: project-779f06c2-8c83-42c2-adf
Cluster: bay-traffic-demo, us-central1-a
Source: https://github.com/4pi314/bay-area-traffic-dashboard
Review source branches and docs/status.md before resuming; main may not include them.
Current API rollout fixes: per-revision strict hostname spread, minDomains 2,
minReadySeconds 5, preStop 15 seconds, termination grace 45 seconds.
No Kubernetes Secrets or TLS private keys are exported in this bundle.
Keep the 511 token privately. Regenerate database/Grafana credentials if rebuilding.
Use pg_restore to restore traffic.dump into a fresh database, then reapply bootstrap
role grants before starting the API/collector. Validate in isolation before production use.
Raw Kubernetes exports are reference inventory, not directly restorable manifests.
The full collector schedule must stay suspended until one controlled live check succeeds.
Billing disablement may remove resources and change the public IP/hostname.
NOTES

tar -czf "$archive" -C "$backup_dir" .
tar -tzf "$archive" >/dev/null
sha256sum "$archive"
printf 'Backup ready: %s\n' "$archive"
printf 'Download and open the archive on your computer before disabling project billing.\n'
printf 'This script has NOT disabled billing. Database restore has NOT been tested.\n'
cloudshell download "$archive"
