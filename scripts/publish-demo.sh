#!/usr/bin/env bash
# Publish the reviewed dashboard to the existing class GKE cluster from Cloud Shell.
set -euo pipefail
cd "$(dirname "$0")/.."
project="${TRAFFIC_PROJECT:-bay-area-traffic-dashboard}"
region=us-central1
expected="gke_${project}_us-central1-a_bay-traffic-demo"
[[ "$(kubectl config current-context)" == "$expected" ]] || { echo "Select the bay-traffic-demo cluster first."; exit 1; }
for tool in gcloud helm kubectl python3 curl; do command -v "$tool" >/dev/null; done
kubectl -n traffic rollout status deployment/traffic-api --timeout=90s
# Build on Cloud Build so Cloud Shell's Docker daemon never has to push.
image="$region-docker.pkg.dev/$project/traffic/api"
tag="map-$(date -u +%Y%m%d%H%M%S)"
gcloud builds submit . --project="$project" --region="$region" --tag="$image:$tag"
digest=$(gcloud artifacts docker images describe "$image:$tag" --project="$project" --format='value(image_summary.digest)')
[[ "$digest" =~ ^sha256:[0-9a-f]{64}$ ]] || { echo 'API image digest unavailable'; exit 1; }
kubectl -n traffic set image deployment/traffic-api api="$image@$digest"
kubectl -n traffic rollout status deployment/traffic-api --timeout=5m
bash scripts/publish-https.sh
