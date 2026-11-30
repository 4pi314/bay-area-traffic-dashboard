# Performance and autoscaling evidence

Original assignment: BJ (Mamadou Jallow). Harness implementation and local verification completed by Alaa Alahmad on November 30, 2026. Final GKE measurements remain operator work.

## Method that matches the accepted proposal

Compare fixed one replica, fixed two replicas, then HPA 2–6 at 50, 100 and 200 users. Use the same immutable image, synthetic PostgreSQL snapshot and request mix. Spawn ten users per second, warm up for 60 seconds, then measure for ten minutes. An earlier task said five minutes; the submitted proposal specifies ten, which is now the runner default and GKE minimum. Keep the collector suspended during controlled synthetic runs.

The Locust mix is 4 incident-list requests, 2 filtered-list requests and 1 summary request. It never calls 511, map tiles or frontend CDNs. Warmup and measured CSVs are separate. Check snapshot ID before/after every run. Retain raw failures and saturated runs.

Record generator host/region/CPU, GKE node specs, image digest, dataset count, actual timing, throughput, p50/p95/p99, error rate, per-pod response counts, CPU/memory/replicas and scale-up/down times. A dedicated GCE load generator matches the design. Cloud Shell is an available fallback but its CPU/network limitations must be reported.

## Verified local harness smoke

See [local smoke](evidence/performance/local-smoke.json) and [raw measured statistics](evidence/performance/local-smoke-stats.csv). This used two users, a two-second warmup and a five-second measurement against a synthetic PostgreSQL-backed API in an isolated local executor. It verifies that the harness, request contracts, output parser and immutable dataset checks work. The raw results are too short and environment-specific to support a GKE performance conclusion. They are not evidence that the 100-user target or autoscaling succeeded.

## Cloud results still required

| Configuration | Users | Measured duration | Throughput / p95 / errors | Scaling evidence |
| --- | --- | --- | --- | --- |
| Fixed 1 | 50 / 100 / 200 | 600s each | Pending operator runs | Baseline |
| Fixed 2 | 50 / 100 / 200 | 600s each | Pending operator runs | Baseline |
| HPA 2–6 | 50 / 100 / 200 | 600s each | Pending operator runs | Record observed changes and delay |

The targets are p95 under 500ms and errors under 1% at 100 users. No GKE pass/fail conclusion exists yet. HPA is CPU-based and may not scale under a low-CPU workload even with many clients. If no scale-out occurs, report that outcome, inspect CPU requests/metrics/bottlenecks and document any controlled tuning and repeat. Do not manufacture a scale event or lower the CPU target silently merely to create a graph.

Use scripts/cloud-evidence.sh --benchmarks for guarded configuration sequencing/resource sampling, or run loadtests/run_benchmarks.py from a separate generator while the operator controls configurations. The script saves/restores the HPA configuration and the replica count it found. It does not reactivate GCP, create resources, seed data or resume collection.

## Optimization rationale

The API uses a bounded process-local PostgreSQL reader pool of at most six connections, avoiding a new TCP/auth handshake for each snapshot read and bounding six replicas to 36 reader connections. It still reads/decodes the active snapshot per request. Database primary keys and snapshot indexes support consistent reads; API pagination caps responses at 200. Actual cloud benchmarks must compare the original image and final image on identical settings to establish any improvement. No speedup claim is made from implementation alone.

## Existing availability evidence

Earlier operator evidence records single-pod recovery with 90/90 HTTP 200 samples. An initial rolling restart had one timeout among 90 samples; the improved shutdown/spread retest recorded 120/120 successful samples. Those tests demonstrate sampled recovery behavior, not multi-user throughput, guaranteed uptime or a version rollout/rollback. Both initial and improved records remain in docs/evidence/recovery/.
