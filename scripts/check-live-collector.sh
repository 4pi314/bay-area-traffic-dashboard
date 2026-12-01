#!/usr/bin/env bash
# Run locally in your authenticated Cloud Shell, never paste the token in chat.
set +x
set -euo pipefail
expected="gke_${TRAFFIC_PROJECT:-bay-area-traffic-dashboard}_us-central1-a_bay-traffic-demo"
[[ "$(kubectl config current-context)" == "$expected" ]] || { echo 'Unexpected kubectl context'; exit 1; }
umask 077
temp=$(mktemp)
trap 'rm -f "$temp"; unset SF511_API_TOKEN' EXIT
read -r -s -p '511 token (hidden; Enter to submit): ' SF511_API_TOKEN
echo
[[ -n "$SF511_API_TOKEN" ]] || { echo 'No token entered; no change made'; exit 1; }
export SF511_API_TOKEN
python3 - "$temp" <<'PY'
import base64,json,os,sys
with open(sys.argv[1],'w') as f:
 json.dump({'data':{'apiToken':base64.b64encode(os.environ['SF511_API_TOKEN'].encode()).decode()}},f)
PY
kubectl -n traffic patch secret traffic-secrets --type=merge --patch-file="$temp"
rm -f "$temp"
unset SF511_API_TOKEN
job="traffic-live-check-$(date -u +%s)"
kubectl -n traffic create job "$job" --from=cronjob/traffic-collector
if ! kubectl -n traffic wait --for=condition=complete "job/$job" --timeout=120s; then
  kubectl -n traffic logs "job/$job" --tail=5
  echo 'Controlled collection did not succeed. Schedule stays suspended; prior snapshot remains active.' >&2
  exit 1
fi
kubectl -n traffic logs "job/$job" --tail=5
echo 'Controlled collection succeeded. Verify real source/freshness in the dashboard before enabling the CronJob.'
echo "Enable after verification: kubectl -n traffic patch cronjob traffic-collector --type=merge -p '{\"spec\":{\"suspend\":false}}'"
