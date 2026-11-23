#!/usr/bin/env bash
# Build and deploy the database-backed DEMO after provision-demo.sh succeeds.
# Run from repository root in Cloud Shell. No 511 call is made by this script.
set +x
set -euo pipefail
PROJECT=bay-area-traffic-dashboard
ZONE=us-central1-a
CLUSTER=bay-traffic-demo
REGISTRY="us-central1-docker.pkg.dev/${PROJECT}/traffic"
VERSION="$(git rev-parse --short HEAD 2>/dev/null || date -u +%Y%m%d%H%M%S)"
command -v docker >/dev/null
command -v kubectl >/dev/null
gcloud container clusters get-credentials "$CLUSTER" --zone="$ZONE" --project="$PROJECT"
expected="gke_${PROJECT}_${ZONE}_${CLUSTER}"
[[ "$(kubectl config current-context)" == "$expected" ]] || { echo 'Unexpected kubectl context'; exit 1; }
gcloud auth configure-docker us-central1-docker.pkg.dev --quiet
docker build -t "$REGISTRY/api:$VERSION" .
docker build -t "$REGISTRY/collector:$VERSION" -f Dockerfile.collector .
docker push "$REGISTRY/api:$VERSION"
docker push "$REGISTRY/collector:$VERSION"
api_digest=$(gcloud artifacts docker images describe "$REGISTRY/api:$VERSION" --format='value(image_summary.digest)')
collector_digest=$(gcloud artifacts docker images describe "$REGISTRY/collector:$VERSION" --format='value(image_summary.digest)')
[[ "$api_digest" == sha256:* && "$collector_digest" == sha256:* ]] || { echo 'Image digest lookup failed'; exit 1; }
export API_IMAGE="$REGISTRY/api@$api_digest" COLLECTOR_IMAGE="$REGISTRY/collector@$collector_digest"
temp=$(mktemp -d)
chmod 700 "$temp"
trap 'rm -rf "$temp"' EXIT
kubectl apply -f k8s/base/namespace.yaml
if ! kubectl -n traffic get secret traffic-secrets >/dev/null 2>&1; then
  # Empty token is deliberate: collector remains suspended, and this script seeds demo data.
  # A received 511 token can be entered securely later through a local file/Secret workflow.
  python3 - "$temp/credentials.env" <<'PY'
import os,secrets,sys
from urllib.parse import quote
owner,reader,writer=[secrets.token_urlsafe(32) for _ in range(3)]
dsn=lambda user,password:f'postgresql://{user}:{quote(password,safe="")}@traffic-db:5432/traffic'
values={'postgresPassword':owner,'readerPassword':reader,'writerPassword':writer,
        'ownerDatabaseUrl':dsn('traffic_owner',owner),'apiDatabaseUrl':dsn('traffic_api',reader),
        'collectorDatabaseUrl':dsn('traffic_collector',writer),'apiToken':''}
fd=os.open(sys.argv[1],os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:
 for key,value in values.items():f.write(f'{key}={value}\n')
PY
  kubectl -n traffic create secret generic traffic-secrets --from-env-file="$temp/credentials.env"
fi
kubectl kustomize k8s/base > "$temp/rendered.yaml"
python3 - "$temp/rendered.yaml" <<'PY'
import os,sys
from pathlib import Path
p=Path(sys.argv[1]); text=p.read_text()
for old,key in [('traffic-api:review','API_IMAGE'),('traffic-collector:review','COLLECTOR_IMAGE')]:
 assert old in text,'Missing image placeholder'
 text=text.replace(old,os.environ[key])
p.write_text(text)
PY
# Recreate only this explicitly named, idempotent setup Job when its image changes.
kubectl -n traffic delete job traffic-schema-v1 --ignore-not-found
kubectl apply -f "$temp/rendered.yaml"
kubectl -n traffic wait --for=condition=complete job/traffic-schema-v1 --timeout=240s
kubectl -n traffic rollout status deployment/traffic-api --timeout=240s
existing_mode=$(kubectl -n traffic exec deployment/traffic-api -- python -c '
import os
from db.store import PostgresRepository,NoSnapshot
try: print(PostgresRepository(os.environ["DATABASE_URL"]).snapshot()[0].mode)
except NoSnapshot: print("empty")
')
if [[ "$existing_mode" == live ]]; then
  echo 'A live snapshot is already active; it was preserved instead of seeding demo data.'
  echo 'Collector was left suspended during this demo deployment. Review before resuming.'
  exit 0
fi
seed="traffic-demo-seed-$(date -u +%s)"
kubectl -n traffic create job "$seed" --from=cronjob/traffic-collector --dry-run=client -o json > "$temp/seed.json"
python3 - "$temp/seed.json" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]); job=json.loads(p.read_text())
c=job['spec']['template']['spec']['containers'][0]
c['command']=['python','-m','db.seed_demo']
c['env']=[v for v in c['env'] if v['name']!='SF511_API_TOKEN']
p.write_text(json.dumps(job))
PY
kubectl apply -f "$temp/seed.json"
kubectl -n traffic wait --for=condition=complete "job/$seed" --timeout=120s
kubectl -n traffic get pods,svc,hpa,cronjob
echo 'Database-backed DEMO deployed. No live provider request has been sent.'
echo 'Preview: kubectl -n traffic port-forward svc/traffic-api 8000:80'
echo 'Then open Cloud Shell Web Preview on port 8000. Next: Ingress/TLS and monitoring in docs/runbook.md.'
