# Observability

Application /metrics implements request counters/histograms, snapshot age, shared rolling-hour provider attempts, latest collection success and database connectivity. Provider gauges are read from shared PostgreSQL and repeated across API replicas: aggregate with max/min, not sum.

values.yaml configures a private, ephemeral kube-prometheus-stack demo; service-monitor.yaml selects the API Service in namespace traffic. dashboard.json contains ten Grafana panels. Follow docs/runbook.md for the required Secret and dashboard ConfigMap.

The app's public Ingress excludes /metrics, /docs and health paths. Grafana uses ClusterIP and port-forward access. Verify these boundaries in the deployed environment. GKE workload stdout logging must be enabled and checked in Cloud Logging; no monitoring or cloud log deployment has yet been demonstrated.

The collector never prints raw HTTP exceptions, URLs, tokens or DSNs. Do not enable credential-bearing HTTP client debug logs. Export real dashboard/query evidence before tearing down ephemeral monitoring storage.

## Cloud Shell preview origin

The user verified Grafana 13.3.1 and Prometheus 3.16.0 from the pinned kube-prometheus-stack 93.9.0 installation. Grafana initially rejected dashboard queries and login with "origin not allowed". The operator corrected the preview hostname and configured GF_SERVER_ROOT_URL as the full HTTPS URL with a trailing slash, and GF_SECURITY_CSRF_TRUSTED_ORIGINS as the exact hostname without a scheme or path. The browser's actual hostname ended in cs-us-west1-ijlt.cloudshell.dev. Always copy the current address from the browser.

These environment settings were applied through kubectl set env on deployment/monitoring-grafana. Preserve them through future Helm changes using grafana.env values. Grafana is reached through a ClusterIP Service and Cloud Shell port forwarding. Reconnect port forwarding after a Grafana rollout.

The error-rate query falls back to zero only when API request-rate samples are available and the 5xx series is absent. If request-rate samples are absent too, the panel stays empty. A zero panel alone does not establish a complete error-free benchmark.
