#!/usr/bin/env bash
# Run in your own Google Cloud Shell. Default mode only prints the plan.
set -euo pipefail
PROJECT="${TRAFFIC_PROJECT:-bay-area-traffic-dashboard}"
REGION=us-central1
ZONE=us-central1-a
CLUSTER=bay-traffic-demo
NODE_SA="traffic-gke-nodes@${PROJECT}.iam.gserviceaccount.com"
cat <<PLAN
Class-demo infrastructure plan:
  Project: $PROJECT
  Zonal GKE Standard cluster: bay-traffic-demo, us-central1-a
  Fixed worker pool: two e2-standard-2 nodes, 20GB standard boot disks each
  Dataplane V2, Workload Identity, workload logging/monitoring
  One e2-small GCE tooling VM; startup schedules a stop after 15 minutes
  Artifact Registry Docker repository: traffic, us-central1
  Keyless node service account: node operation + this repository's image-read access

This step does not create an application load balancer or expose the dashboard.
Later deployment adds the PostgreSQL PVC and one Traefik load balancer.
Credits are not a hard spending cap. Review current prices and teardown timing.
PLAN
if [[ "${1:---plan}" != --apply ]]; then
  echo 'Plan only. After reviewing it, use: bash scripts/provision-demo.sh --apply'
  exit 0
fi
command -v gcloud >/dev/null
[[ "$(gcloud config get-value project)" == "$PROJECT" ]] || { echo "Select $PROJECT in gcloud before continuing." >&2; exit 1; }
gcloud projects describe "$PROJECT" --format='value(projectId)' >/dev/null
if [[ "$(gcloud billing projects describe "$PROJECT" --format='value(billingEnabled)')" != True ]]; then
  echo 'This project needs an active billing account with available credits. No resources created.' >&2
  exit 1
fi
gcloud services enable compute.googleapis.com container.googleapis.com artifactregistry.googleapis.com \
  iam.googleapis.com logging.googleapis.com monitoring.googleapis.com cloudbuild.googleapis.com
if ! gcloud artifacts repositories describe traffic --location="$REGION" >/dev/null 2>&1; then
  gcloud artifacts repositories create traffic --location="$REGION" --repository-format=docker \
    --description='CS571 Bay Area Traffic application images'
fi
if ! gcloud iam service-accounts describe "$NODE_SA" >/dev/null 2>&1; then
  gcloud iam service-accounts create traffic-gke-nodes --display-name='Traffic GKE nodes'
fi
gcloud projects add-iam-policy-binding "$PROJECT" --member="serviceAccount:$NODE_SA" \
  --role=roles/container.defaultNodeServiceAccount --condition=None --quiet >/dev/null
gcloud artifacts repositories add-iam-policy-binding traffic --location="$REGION" \
  --member="serviceAccount:$NODE_SA" --role=roles/artifactregistry.reader --quiet >/dev/null

startup=$(mktemp)
trap 'rm -f "$startup"' EXIT
cat > "$startup" <<'STARTUP'
#!/bin/bash
set -euo pipefail
# Keep a failed tooling install from leaving the separate VM running indefinitely.
shutdown -h +15
apt-get update
apt-get install -y docker.io curl ca-certificates
systemctl enable --now docker
work=$(mktemp -d)
cd "$work"
curl -fsSLO https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl
curl -fsSLO https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256
echo "$(cat kubectl.sha256)  kubectl" | sha256sum --check
install -m 0755 kubectl /usr/local/bin/kubectl
echo 'CS571 tooling verification'
docker --version
kubectl version --client
command -v gcloud >/dev/null && gcloud version || true
STARTUP
if ! gcloud compute instances describe bay-traffic-admin --zone="$ZONE" >/dev/null 2>&1; then
  gcloud compute instances create bay-traffic-admin --zone="$ZONE" --machine-type=e2-small \
    --image-family=debian-12 --image-project=debian-cloud --boot-disk-size=10GB --boot-disk-type=pd-standard \
    --no-service-account --no-scopes --metadata=block-project-ssh-keys=TRUE,enable-oslogin=TRUE \
    --metadata-from-file=startup-script="$startup" --labels=app=bay-area-traffic,course=cs571
fi
if ! gcloud container clusters describe "$CLUSTER" --zone="$ZONE" >/dev/null 2>&1; then
  gcloud container clusters create "$CLUSTER" --zone="$ZONE" --num-nodes=2 \
    --machine-type=e2-standard-2 --disk-size=20 --disk-type=pd-standard --release-channel=regular \
    --enable-ip-alias --enable-dataplane-v2 --workload-pool="${PROJECT}.svc.id.goog" \
    --service-account="$NODE_SA" --scopes=cloud-platform --logging=SYSTEM,WORKLOAD --monitoring=SYSTEM \
    --enable-autorepair --enable-autoupgrade --no-enable-basic-auth --no-issue-client-certificate \
    --labels=app=bay-area-traffic,course=cs571
fi
gcloud container clusters get-credentials "$CLUSTER" --zone="$ZONE" --project="$PROJECT"
kubectl get nodes
echo 'Infrastructure exists. Review its cost/status, then read scripts/deploy-base.sh and docs/runbook.md.'
