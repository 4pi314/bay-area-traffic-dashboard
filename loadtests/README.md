# Performance and recovery evidence

locustfile.py exercises cached incident list/filter/summary endpoints only. It never calls 511 or fetches map tiles. Install a current Locust 2.x in a separate environment and record the exact version used.

Before testing, suspend real collection and explicitly seed a synthetic PostgreSQL snapshot. Keep its demo label. Use a separate load-generator VM/laptop; never benchmark the in-memory fixture mode as proof of PostgreSQL/GKE performance.

Example after installing Locust:
```sh
locust -f loadtests/locustfile.py --headless --host https://REPLACE_HOSTNAME --users 50 --spawn-rate 10 --run-time 5m --csv benchmark-output/fixed-1-50
```

Repeat for 50, 100 and 200 users with fixed one replica, fixed two replicas and HPA. Create the output directory first. Use an overlay without HPA for fixed-replica baselines; do not fight the active HPA with manual scale commands. Record warmup, dataset size, cluster/machine specs, image digest, test duration, network placement and concurrent jobs.

Retain raw CSVs and graphs: throughput, p50/p95/p99, errors, CPU/memory, replicas, scaling delay and recovery time. Initial targets are p95 <500ms and errors <1% at 100 users; **no measured benchmark results exist yet**. Explain saturation and tuning decisions rather than selecting only favorable runs.

Recovery tasks: controlled API pod deletion, rolling update/rollback, and PostgreSQL backup/restore in a separate temporary database. Include timestamps and availability observations. Multiple API replicas do not remove the single-database availability limitation.
