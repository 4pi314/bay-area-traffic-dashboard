# Observability

Application /metrics implements request counters/histograms, snapshot age, shared rolling-hour provider attempts, latest collection success and database connectivity. Provider gauges are read from shared PostgreSQL and repeated across API replicas: aggregate with max/min, not sum.

values.yaml configures a private, ephemeral kube-prometheus-stack demo; service-monitor.yaml selects the API Service in namespace traffic. dashboard.json contains ten Grafana panels. Follow docs/runbook.md for the required Secret and dashboard ConfigMap.

The app's public Ingress excludes /metrics, /docs and health paths. Grafana uses ClusterIP and port-forward access. Verify these boundaries in the deployed environment. GKE workload stdout logging must be enabled and checked in Cloud Logging; no monitoring or cloud log deployment has yet been demonstrated.

The collector never prints raw HTTP exceptions, URLs, tokens or DSNs. Do not enable credential-bearing HTTP client debug logs. Export real dashboard/query evidence before tearing down ephemeral monitoring storage.
