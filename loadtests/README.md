# Performance and recovery evidence

locustfile.py exercises cached incident list/filter/summary endpoints only. It never calls 511 or fetches map tiles. Install a current Locust 2.x in a separate environment and record the exact version used.

Before testing, suspend real collection and explicitly seed a synthetic PostgreSQL snapshot. Keep its demo label. Use a separate load-generator VM/laptop; never benchmark the in-memory fixture mode as proof of PostgreSQL/GKE performance.

Example after installing Locust:
```sh
locust -f loadtests/locustfile.py --headless --host https://REPLACE_HOSTNAME --users 50 --spawn-rate 10 --run-time 10m --csv benchmark-output/fixed-1-50
```

Repeat for 50, 100 and 200 users with fixed one replica, fixed two replicas and HPA. Create the output directory first. Use an overlay without HPA for fixed-replica baselines; do not fight the active HPA with manual scale commands. Record warmup, dataset size, cluster/machine specs, image digest, test duration, network placement and concurrent jobs.

Retain raw CSVs and graphs: throughput, p50/p95/p99, errors, CPU/memory, replicas, scaling delay and recovery time. Initial targets are p95 <500ms and errors <1% at 100 users; **no measured benchmark results exist yet**. Explain saturation and tuning decisions rather than selecting only favorable runs.

Recovery tasks: controlled API pod deletion, rolling update/rollback, and PostgreSQL backup/restore in a separate temporary database. Include timestamps and availability observations. Multiple API replicas do not remove the single-database availability limitation.

## Repeatable runner (completed by Alaa)

Install loadtests/requirements.txt. Use python -m loadtests.run_benchmarks --help. The default is a separate 60-second warmup followed by a 600-second measured run for each of 50/100/200 users at spawn rate 10/second, matching the accepted proposal. GKE mode requires trusted HTTPS, a synthetic snapshot, an immutable image digest and explicit operator confirmation. Raw measured and warmup CSVs are kept separately. Snapshot changes invalidate the comparison.

The cloud coordinator can run bash scripts/cloud-evidence.sh --benchmarks to sequence fixed-one, fixed-two and HPA configurations while capturing CPU/memory/replica observations and restoring the original HPA afterward. Nine measured runs take at least 90 minutes plus warmup and configuration transitions. Record the generator location; a dedicated GCE generator better matches the proposal than Cloud Shell and avoids generator CPU limits.

Local smoke validates the runner only. It cannot establish GKE latency targets, load balancing or HPA scaling. Original assignment: BJ. Implementation and local verification: Alaa Alahmad. Actual GKE measurements remain pending.
