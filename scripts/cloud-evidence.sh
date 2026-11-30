#!/usr/bin/env bash
# Read checks by default. Benchmarks/rollouts require an explicit action.
set +x
set -euo pipefail
PROJECT="${TRAFFIC_PROJECT:?Export the intended TRAFFIC_PROJECT first}"
expected="gke_${PROJECT}_us-central1-a_bay-traffic-demo"
[[ "$(kubectl config current-context)" == "$expected" ]] || { echo 'Wrong Kubernetes context; no changes made.' >&2; exit 1; }
ACTION="${1:---check}"
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT="${TRAFFIC_EVIDENCE_DIR:-test-artifacts/cloud-$STAMP}"
mkdir -p "$OUT"
chmod 700 "$OUT"
case "$ACTION" in
 --check)
  kubectl get nodes -o wide > "$OUT/nodes.txt"
  kubectl top nodes > "$OUT/node-usage.txt"
  kubectl -n traffic get pods,deploy,svc,hpa,cronjob,pvc -o wide > "$OUT/workloads.txt"
  kubectl -n traffic get deployment traffic-api -o json > "$OUT/api-deployment.json"
  kubectl get daemonsets -A > "$OUT/daemonsets.txt"
  kubectl -n traffic get jobs --sort-by=.metadata.creationTimestamp > "$OUT/jobs.txt"
  kubectl -n traffic get networkpolicy > "$OUT/policies.txt"
  kubectl -n traffic get serviceaccount traffic-api traffic-collector > "$OUT/accounts.txt"
  kubectl -n traffic auth can-i get secrets --as="system:serviceaccount:traffic:traffic-api" > "$OUT/api-secret-rbac.txt"
  kubectl -n traffic logs deployment/traffic-api -c api --tail=30 > "$OUT/api-logs.txt"
  printf 'Read-only evidence saved to %s. No Secrets were exported.\n' "$OUT"
  ;;
 --benchmarks)
  : "${TRAFFIC_URL:?Set the current trusted HTTPS application origin}"
  # This action is for the agreed synthetic test window, never the live dataset.
  [[ "$(kubectl -n traffic get cronjob traffic-collector -o jsonpath='{.spec.suspend}')" == true ]] || { echo 'Suspend collector before synthetic benchmarks.' >&2; exit 1; }
  python3 - "$TRAFFIC_URL" <<'PY'
import json,sys,urllib.request
from urllib.parse import urlsplit
u=urlsplit(sys.argv[1]); assert u.scheme=='https' and not u.username and not u.password and not u.query and not u.fragment and u.path in ('','/'), 'Origin only'
with urllib.request.urlopen(sys.argv[1].rstrip('/')+'/api/summary',timeout=10) as r: d=json.load(r)
assert d['meta']['mode']=='demo','Only benchmark an explicitly seeded synthetic snapshot'
print('Synthetic dataset verified:',d['total'],'reports')
PY
  kubectl -n traffic exec deployment/traffic-api -c api -- python -c 'import os; from db.store import PostgresRepository; assert os.environ.get("DATA_MODE")=="live"; assert PostgresRepository(os.environ["DATABASE_URL"]).ready(); print("PostgreSQL-backed API verified")'
  kubectl -n traffic get hpa traffic-api -o json > "$OUT/hpa-original.json"
  kubectl -n traffic get deployment traffic-api -o jsonpath='{.spec.replicas}' > "$OUT/replicas-original.txt"
  image=$(kubectl -n traffic get deployment traffic-api -o jsonpath='{.spec.template.spec.containers[?(@.name=="api")].image}')
  [[ "$image" == *@sha256:* ]] || { echo 'Pin an immutable API image before comparison.' >&2; exit 1; }
  restore_hpa() {
    [[ -n "${sampler_pid:-}" ]] && kill "$sampler_pid" 2>/dev/null || true
    python3 - "$OUT/hpa-original.json" <<'PY' | kubectl apply -f - >/dev/null
import json,sys
x=json.load(open(sys.argv[1])); x.pop('status',None)
for k in ['uid','resourceVersion','creationTimestamp','managedFields']: x['metadata'].pop(k,None)
print(json.dumps(x))
PY
    kubectl -n traffic scale deployment traffic-api --replicas="$(cat "$OUT/replicas-original.txt")" >/dev/null
  }
  trap restore_hpa EXIT
  sample() {
    while true; do
      date -u '+%Y-%m-%dT%H:%M:%SZ'
      kubectl -n traffic get hpa traffic-api --ignore-not-found
      kubectl -n traffic get deployment traffic-api
      kubectl -n traffic top pods -l app=traffic-api
      sleep 15
    done
  }
  for config in fixed-1 fixed-2 hpa; do
    if [[ "$config" == hpa ]]; then restore_hpa; else
      kubectl -n traffic delete hpa traffic-api --ignore-not-found
      kubectl -n traffic scale deployment traffic-api --replicas="${config#fixed-}"
    fi
    kubectl -n traffic rollout status deployment/traffic-api --timeout=240s
    sample > "$OUT/$config-resources.txt" 2>&1 & sampler_pid=$!
    python3 -m loadtests.run_benchmarks --host "$TRAFFIC_URL" --configuration "$config" \
      --environment gke --operator-confirmed --image-digest "${image##*@}" \
      --generator-location 'GCP Cloud Shell; record region and CPU limits in report' --output "$OUT/benchmarks"
    kill "$sampler_pid" 2>/dev/null || true; sampler_pid=''
  done
  python3 -m scripts.verify_distribution --host "$TRAFFIC_URL" --output "$OUT/distribution.json"
  echo "Measurements saved to $OUT. Review raw results and targets; do not assume HPA scaled."
  ;;
 --rollout)
  : "${TRAFFIC_URL:?Set current trusted HTTPS origin}"
  : "${TRAFFIC_NEW_IMAGE:?Set the newly built API image at an immutable digest}"
  [[ "$TRAFFIC_NEW_IMAGE" == "us-central1-docker.pkg.dev/$PROJECT/traffic/api@sha256:"* ]] || { echo 'Unexpected image repository or non-digest image.' >&2; exit 1; }
  old_image=$(kubectl -n traffic get deployment traffic-api -o jsonpath='{.spec.template.spec.containers[?(@.name=="api")].image}')
  [[ "$old_image" != "$TRAFFIC_NEW_IMAGE" ]] || { echo 'A different version is needed to demonstrate update and rollback.' >&2; exit 1; }
  printf '%s\n' "$old_image" > "$OUT/previous-image.txt"
  # Monitor in a second terminal for the whole update AND rollback; see guide.
  kubectl -n traffic set image deployment/traffic-api "api=$TRAFFIC_NEW_IMAGE"
  kubectl -n traffic rollout status deployment/traffic-api --timeout=240s
  kubectl -n traffic get pods -l app=traffic-api -o wide > "$OUT/new-version.txt"
  kubectl -n traffic set image deployment/traffic-api "api=$old_image"
  kubectl -n traffic rollout status deployment/traffic-api --timeout=240s
  kubectl -n traffic get pods -l app=traffic-api -o wide > "$OUT/rollback.txt"
  kubectl -n traffic rollout history deployment/traffic-api > "$OUT/history.txt"
  echo "Version update and return to previous digest completed; inspect the concurrent HTTP monitor and evidence at $OUT."
  ;;
 *) echo 'Use --check, --benchmarks or --rollout' >&2; exit 2 ;;
esac
