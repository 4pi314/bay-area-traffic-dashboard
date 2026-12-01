#!/usr/bin/env bash
# Rerun independently after a DNS or ACME delay without rebuilding the application.
set -euo pipefail
cd "$(dirname "$0")/.."
expected="gke_${TRAFFIC_PROJECT:-bay-area-traffic-dashboard}_us-central1-a_bay-traffic-demo"
[[ "$(kubectl config current-context)" == "$expected" ]] || { echo 'Unexpected cluster'; exit 1; }
kubectl -n traffic get service traffic-api >/dev/null
read -r -p 'Contact email for the Let’s Encrypt certificate: ' email
[[ "$email" =~ ^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$ ]] || { echo 'Enter a valid contact email'; exit 1; }
helm upgrade --install cert-manager oci://quay.io/jetstack/charts/cert-manager \
  --version v1.21.3 -n cert-manager --create-namespace --set crds.enabled=true --wait --timeout 8m
helm upgrade --install traefik traefik --repo https://traefik.github.io/charts \
  --version 42.4.0 -n ingress-system --create-namespace -f k8s/ingress/traefik-values.yaml --wait --timeout 8m
echo 'Waiting up to five minutes for GKE to assign the Traefik public IP.'
if ! kubectl -n ingress-system wait --for=jsonpath='{.status.loadBalancer.ingress[0].ip}' service/traefik --timeout=5m; then
  kubectl -n ingress-system describe service traefik >&2
  echo 'Check the Service events above. Once GKE assigns the public IP, rerun this script.' >&2
  exit 1
fi
ip=$(kubectl -n ingress-system get service traefik -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
python3 -c 'import ipaddress,sys; ip=ipaddress.IPv4Address(sys.argv[1]); sys.exit(0 if ip.is_global else "Waiting for a public IPv4 address")' "$ip"
host="bay-traffic.${ip//./-}.sslip.io"
python3 - "$host" "$ip" <<'PY'
import socket, sys
if sys.argv[2] not in socket.gethostbyname_ex(sys.argv[1])[2]:
    sys.exit("DNS does not yet point to the load balancer. Rerun publish-https.sh later.")
PY
kubectl apply -f k8s/ingress/acme-solver-policy.yaml
# Reuse both issuers from the project template. Each ACME environment uses its own
# certificate/secret so a retry never replaces a trusted certificate with staging.
sed '/^kind: Ingress$/,$d' k8s/ingress/ingress.template.yaml |
  sed '/^apiVersion: networking.k8s.io\/v1$/d;s/REPLACE_ACME_EMAIL/'"$email"'/g' |
  kubectl apply -f -
wait_certificate() {
  local name=$1
  kubectl -n traffic wait --for=create "certificate/$name" --timeout=90s
  if ! kubectl -n traffic wait --for=condition=Ready "certificate/$name" --timeout=6m; then
    kubectl -n traffic get certificate,certificaterequest,order,challenge
    echo 'Resolve the reported DNS/issuer/challenge condition, then rerun scripts/publish-https.sh.'
    return 1
  fi
}
kubectl apply -f - <<YAML
apiVersion: cert-manager.io/v1
kind: Certificate
metadata: {name: traffic-staging, namespace: traffic}
spec:
  secretName: traffic-tls-staging
  dnsNames: [$host]
  issuerRef: {name: letsencrypt-staging, kind: ClusterIssuer}
YAML
wait_certificate traffic-staging
# Serve dashboard routes only on the HTTPS entrypoint; cert-manager's dedicated
# challenge Ingress remains reachable on port 80 for issuance and renewal.
sed -n '/^apiVersion: networking.k8s.io\/v1$/,$p' k8s/ingress/ingress.template.yaml |
  sed -e "s/REPLACE_HOSTNAME/$host/g" \
      -e 's/cert-manager.io\/cluster-issuer: letsencrypt-staging/cert-manager.io\/cluster-issuer: letsencrypt-production\n    traefik.ingress.kubernetes.io\/router.entrypoints: websecure/' |
  kubectl apply -f -
wait_certificate traffic-tls
origin="https://$host"
check=(curl --fail --silent --show-error --retry 6 --retry-all-errors --retry-delay 3 --max-time 12)
"${check[@]}" "$origin/" >/dev/null
"${check[@]}" "$origin/api/incidents?limit=1" |
  python3 -c 'import json,sys; d=json.load(sys.stdin); print("Verified incident API:",d["meta"]["mode"],"snapshot;",d["total"],"incidents")'
"${check[@]}" "$origin/api/summary" >/dev/null
printf 'Dashboard: %s/\nIncidents: %s/api/incidents\nSummary: %s/api/summary\n' "$origin" "$origin" "$origin"
