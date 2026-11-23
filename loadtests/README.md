# Benchmark workstream

Add a Locust workload and reproducible commands. Test the app's cached data endpoints under 50/100/200 users with one replica, two replicas and HPA. Do not load-test 511 or OpenStreetMap. Record environment and duration, p50/p95/p99 latency, throughput, errors, CPU/memory, replicas and scaling delay. Initial target: p95 under 500ms and errors below 1% at 100 users. No measured benchmark results exist yet.
