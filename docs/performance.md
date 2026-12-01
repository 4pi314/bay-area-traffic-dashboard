# Measured GKE performance

Locust 2.43.3 ran from Cloud Shell against the public HTTPS API at 50, 100 and 200 concurrent users on November 30, 2026 (Pacific; December 1 UTC). Each run lasted approximately two minutes including ramp-up. HPA was enabled at 2–6 replicas. The workload used incident list, filtered list and summary endpoints in a 4:2:1 ratio with 0.2–1.0 second waits. The live collector continued its two-minute schedule; load requests used stored snapshots and did not call 511 or map tiles.

## Client results

| Users | Requests | Failures | Failure rate | Requests/s | Mean ms | p95 ms |
| --- | --- | --- | --- | --- | --- | --- |
| 50 | 8,355 | 7 | 0.084% | 70.66 | 81.08 | 94 |
| 100 | 15,002 | 14 | 0.093% | 125.76 | 164.81 | 150 |
| 200 | 22,887 | 16 | 0.070% | 191.76 | 359.13 | 580 |

Values come from the Aggregated rows of the [raw exported CSVs](evidence/performance/gke-20261201/). Periodic CSV exports and final console counters can differ slightly. Failure CSVs record DNS resolution errors; these remain included in the client failure rate. Server-side Grafana p95 excludes client DNS/network time and must not replace the client measurements.

The 100-user run met the project's 500 ms p95 and 1% failure targets during this sample. At 200 users, throughput increased to 191.76 requests/s while p95 rose to 580 ms. This identifies a useful next tuning point rather than proving unlimited scaling.

## Scaling and distribution

The recorded deployment used GKE Standard in `us-central1-a`, with two `e2-standard-2` workers and PostgreSQL 17 on a 5 GiB persistent volume. The API requested 100m CPU and 128 MiB memory per pod, with limits of 500m CPU and 384 MiB. HPA targeted 60% of requested CPU, minimum two and maximum six replicas.

HPA events recorded scale-out to four and then six replicas. The final observation reported six current/desired replicas and `ScalingLimited=True` at the configured ceiling. Workers remained at two. The screenshots below retain the observed deployment, CPU, memory and storage metrics.

![Recorded HPA-associated API scale-out](assets/grafana-scale-out.png)

![Recorded API load and snapshot freshness](assets/grafana-load.png)

A separate [60-request distribution sample](evidence/performance/gke-20261201/distribution.json) recorded 30 responses from each of two pods, zero failures and no missing identity headers. It establishes that both replicas served sampled requests; it is not a general guarantee of uniform distribution.

## Interpretation and reproducibility

These were short HPA-enabled demonstration runs, including ramp-up and a changing live dataset. They do not establish sustained capacity, fixed-one versus fixed-two speedup, scale-down behavior, or the outcome of a 15,000-request burst. The longest observed client tails and DNS errors warrant further investigation before production sizing.

The [Locust workload](../loadtests/locustfile.py), [guarded harness](../loadtests/run_benchmarks.py) and [load-test guide](../loadtests/README.md) support repeatable controlled experiments. The guarded harness's longer warm-up-separated synthetic-data matrix is a separate procedure from the short runs reported here. Compare its output only when that procedure is actually executed.

## Recovery evidence

Earlier sampled exercises recorded 90/90 HTTP successes during single-pod replacement, 89/90 during the initial rolling restart, and 120/120 after node-spreading and shutdown-drain mitigation. See [the retained recovery records](evidence/recovery/rolling-restart-retest.md). An isolated synthetic PostgreSQL backup/restore and permission exercise is documented in [database recovery](database-recovery.md). These do not establish database high availability or a production recovery-time guarantee.
